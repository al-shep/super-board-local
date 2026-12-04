#!/usr/bin/env python3
"""The fork's gh inventory finds every way the pack reaches gh, and the committed list is current.

Fork-only suite. The scanner is fork-tools/forge-inventory.py. Nothing here runs gh or
touches the network: the scanner only reads files.

Run directly:  python3 tests/test_forge_inventory.py
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'fork-tools/forge-inventory.py'
spec = importlib.util.spec_from_file_location('forge_inventory', TOOL)
inv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inv)


def scan(name, text, not_commands=()):
    found = inv.Scan(not_commands)
    text = textwrap.dedent(text).lstrip('\n')
    if name.endswith('.sh'):
        found.find_wrappers(text)
    found.scan(name, text)
    return found


def one(found, **want):
    """The single site matching want."""
    hits = [s for s in found.sites if all(s.get(k) == v for k, v in want.items())]
    assert len(hits) == 1, f'{len(hits)} sites match {want}: {[(s["line"], s["signature"]) for s in found.sites]}'
    return hits[0]


def reasons(found):
    return {(s['line'], s['reason']) for s in found.skipped}


class ShellTests(unittest.TestCase):
    def test_direct_command_keeps_flags_and_marks_conditional_ones(self):
        found = scan('gate.sh', '''
            python3 "$GITHUB_READ" --check
            if gh pr merge "$PR" ${REPO:+--repo "$REPO"} --squash --delete-branch \\
                 ${SUBJECT:+--subject "$SUBJECT"} --match-head-commit "$HEAD_SHA" 2>&1 | tail -3 >&2; then
              echo merged
            fi
        ''')
        site = one(found, signature='pr merge')
        self.assertEqual((site['line'], site['context'], site['via'], site['group'], site['write']),
                         (2, 'exec', 'gh', 'plain', True))
        self.assertEqual(site['flags'], ['--repo?', '--squash', '--delete-branch', '--subject?', '--match-head-commit'])
        self.assertEqual(len(found.sites), 1, 'the --check call runs no gh command')

    def test_read_helper_call_carries_kind_fields_and_filter(self):
        found = scan('gate.sh', '''
            pr_head() { python3 "$GITHUB_READ" --kind head -- pr view "$PR" --json headRefName,headRefOid \\
              -q '.headRefName + " " + .headRefOid'; }
        ''')
        site = one(found, signature='pr view')
        self.assertEqual((site['via'], site['kind'], site['write']), ('read helper, --kind head', 'head', False))
        self.assertEqual(site['json'], ['headRefName', 'headRefOid'])
        self.assertEqual(site['jq'], '.headRefName + " " + .headRefOid')

    def test_wrapper_functions_are_followed_to_their_callers(self):
        found = scan('run.sh', '''
            gh_write_once() {
              gh "$@" || exit 79
            }
            gh_read() {
              if [ -f "$HERE/super-board-github-read.py" ]; then
                python3 "$HERE/super-board-github-read.py" --kind json -- "$@"
              else
                gh "$@"
              fi
            }
            sb_gh_required_read() { local kind="$1"; shift; python3 "$SB_GITHUB_READ" --kind "$kind" -- "$@"; }
            gh_write_once issue edit "$issue" --add-assignee "$BOT_LOGIN" >/dev/null 2>&1 || true
            out=$(gh_read api graphql -f query='query{rateLimit{remaining}}') || return $?
            payload=$(sb_gh_required_read quota api rate_limit) || return $?
        ''')
        self.assertEqual(one(found, signature='issue edit')['via'], 'gh_write_once()')
        self.assertEqual(one(found, signature='issue edit')['flags'], ['--add-assignee'])
        self.assertEqual(one(found, group='graphql')['via'], 'gh_read(), read helper, --kind json')
        self.assertEqual(one(found, signature='api GET rate_limit')['kind'], 'quota')
        self.assertEqual(len(found.sites), 3)
        self.assertEqual({r for _, r in reasons(found)}, {'wrapper definition'})

    def test_command_substitution_inside_quotes_and_pipelines(self):
        found = scan('x.sh', '''
            PAYLOAD=$(merge "$(gh api rate_limit 2>/dev/null || echo '{}')")
            jq -n --rawfile b "$NEW" '{body: $b}' | gh api -X PATCH "repos/{owner}/{repo}/pulls/$PR" --input - >/dev/null 2>&1
        ''')
        self.assertEqual(one(found, signature='api GET rate_limit')['flags'], [])
        patch = one(found, line=2)
        self.assertEqual((patch['signature'], patch['method'], patch['write']),
                         ('api PATCH repos/{owner}/{repo}/pulls/{n}', 'PATCH', True))

    def test_graphql_over_several_lines(self):
        found = scan('card.sh', '''
            load() {
              out=$(gh api graphql --paginate --slurp -f query='query($owner:String!,$number:Int!){
                  repositoryOwner(login:$owner){ ... on ProjectV2Owner { projectV2(number:$number){ id
                    field(name:"Status"){ ... on ProjectV2SingleSelectField { id options { id name } } } } } } }' \\
                  -F owner="$OWNER" -F number="$NUMBER") || return $?
            }
        ''')
        site = one(found, group='graphql')
        self.assertEqual((site['line'], site['op'], site['projects'], site['write']), (2, 'query', True, False))
        self.assertEqual(site['shape'], 'repositoryOwner{on ProjectV2Owner{projectV2}}')
        self.assertEqual(site['fields'], ['query', 'owner', 'number'])

    def test_array_arguments_are_expanded(self):
        found = scan('file.sh', '''
            REPO_FLAG=(-R "$(echo "$REPO" | sed -E 's#x##')")
            for l in "${LABELS[@]}"; do LABEL_ARGS+=(--label "$l"); done
            URL=$(gh issue create "${REPO_FLAG[@]}" --title "$T" --body-file "$B" "${LABEL_ARGS[@]}")
            gh label create "$l" ${REPO_FLAG[@]+"${REPO_FLAG[@]}"} --color 5319E7 --force >/dev/null 2>&1 || true
        ''')
        self.assertEqual(one(found, signature='issue create')['flags'], ['-R?', '--title', '--body-file', '--label?'])
        self.assertEqual(one(found, signature='label create')['flags'], ['-R?', '--color', '--force'])

    def test_comments_are_not_call_sites_and_message_text_must_be_explained(self):
        text = '''
            # one gh pr view per card would be too many
            log "claim failed (race or gh api error)"
        '''
        found = scan('x.sh', text)
        self.assertEqual(found.sites, [])
        self.assertEqual(reasons(found), {(1, 'comment'), (2, 'unparsed')})
        excused = scan('x.sh', text, [{'file': 'x.sh', 'contains': 'gh api error', 'reason': 'log message'}])
        self.assertEqual(reasons(excused), {(1, 'comment'), (2, 'log message')})

    def test_here_documents(self):
        found = scan('lane.sh', '''
            exec python3 - "$0" "$@" <<'PY'
            import subprocess
            prompt = (f"Read issue #{n} with "
                      f".claude/bin/super-board-github-read.py --kind issue -- issue view {n} --json number,title,body and "
                      f"--kind comments -- api repos/{{owner}}/{{repo}}/issues/{n}/comments --paginate --slurp. ")
            subprocess.run(['gh', 'pr', 'ready', str(n)])
            PY
            while read -r n; do :; done <<EOF
            $(gh pr list --state open --json number --jq '.[].number')
            EOF
        ''')
        body = one(found, signature='issue view')
        self.assertEqual((body['line'], body['context'], body['kind']), (4, 'text', 'issue'))
        comments = one(found, signature='api GET repos/{owner}/{repo}/issues/{n}/comments')
        self.assertEqual((comments['line'], comments['flags']), (5, ['--paginate', '--slurp']))
        self.assertEqual((one(found, signature='pr ready')['line'], one(found, signature='pr ready')['context']), (6, 'exec'))
        self.assertEqual(one(found, signature='pr list')['line'], 9)
        self.assertEqual(len(found.sites), 4)


class PythonTests(unittest.TestCase):
    def test_literal_argument_lists(self):
        found = scan('setup.py', '''
            import subprocess
            def migrate(issue, added, repo):
                subprocess.run(['gh', 'label', 'create', 'qa', '--repo', repo, '--color', 'D93F0B'])
                args = ['gh', 'issue', 'edit', str(issue['number']), '--repo', repo]
                if added:
                    args += ['--add-label', ','.join(sorted(added))]
                subprocess.run(args)
        ''')
        self.assertEqual(one(found, signature='label create')['flags'], ['--repo', '--color'])
        edit = one(found, signature='issue edit')
        self.assertEqual((edit['line'], edit['flags'], edit['via']), (4, ['--repo', '--add-label?'], 'subprocess'))

    def test_wrapper_function_is_followed_to_its_callers(self):
        found = scan('status.py', '''
            import os, subprocess
            QUERY = """query($owner:String!){ repositoryOwner(login:$owner){ ... on ProjectV2Owner { projectV2(number:1){ id } } } }"""
            def gh(*args, check=True):
                return subprocess.run(["gh", *args], capture_output=True).stdout
            def page(owner):
                args = ["api", "graphql", "-f", f"query={QUERY}", "-F", f"owner={owner}"]
                return gh(*args)
            def reason(n):
                return gh("issue", "view", str(n), "--json", "comments", check=False)
            def pulls(cwd):
                exe = os.environ.get("CLEANUP_WT_GH", "gh")
                def run(*args):
                    return subprocess.run([exe] + list(args), cwd=cwd)
                return run("pr", "list", "--state", "merged", "--json", "headRefName,headRefOid")
        ''')
        self.assertEqual(one(found, group='graphql')['shape'], 'repositoryOwner{on ProjectV2Owner{projectV2}}')
        view = one(found, signature='issue view')
        self.assertEqual((view['line'], view['via'], view['json']), (9, 'gh()', ['comments']))
        self.assertEqual(one(found, signature='pr list')['json'], ['headRefName', 'headRefOid'])
        self.assertEqual(len(found.sites), 3, 'subprocess.run is not the local run() wrapper')
        self.assertEqual(reasons(found), {(3, 'wrapper definition'), (4, 'wrapper definition'), (11, 'not a command'),
                                          (12, 'wrapper definition'), (13, 'wrapper definition')})

    def test_query_sent_on_standard_input_is_resolved(self):
        found = scan('setup.py', '''
            import json, subprocess
            ITEM_Q = "query($id:ID!){node(id:$id){... on ProjectV2Item{id status:fieldValueByName(name:\\"Status\\"){... on ProjectV2ItemFieldSingleSelectValue{name}}}}}"
            UPDATE_M = "mutation($id:ID!){updateProjectV2Field(input:{fieldId:$id}){projectV2Field{... on ProjectV2SingleSelectField{options{id}}}}}"
            def gh_json(*args, input=None):
                return json.loads(subprocess.run(["gh", *args], input=input).stdout)
            def gql(query, variables):
                return gh_json("api", "graphql", "--input", "-", input=json.dumps({"query": query, "variables": variables}))
            def node_query(query, variables):
                return gql(query, variables)
            def restore(key, fid):
                gql(UPDATE_M, {'id': fid})
                return node_query(ITEM_Q, {'id': key})
        ''')
        update = one(found, op='mutation')
        self.assertEqual((update['line'], update['via'], update['write']), (11, 'gql()', True))
        self.assertEqual(update['signature'], 'api graphql mutation updateProjectV2Field{projectV2Field}')
        read = one(found, op='query')
        self.assertEqual((read['line'], read['shape']), (12, 'node{on ProjectV2Item{id fieldValueByName}}'))

    def test_read_helper_from_python(self):
        found = scan('ready.py', '''
            import importlib.util, subprocess, sys
            from pathlib import Path
            spec = importlib.util.spec_from_file_location("github_read", Path(__file__).with_name("super-board-github-read.py"))
            github_read = importlib.util.module_from_spec(spec)
            def hydrate(card):
                helper = Path(__file__).with_name('super-board-github-read.py')
                def read_issue(number, kind, fields):
                    return subprocess.run([sys.executable, str(helper), '--kind', kind, '--', 'issue', 'view', str(number), '--json', fields])
                read_issue(card['number'], 'issue', 'number,title,body')
                read_issue(card['number'], 'json', 'labels')
            class GitHub:
                @staticmethod
                def read(*args):
                    return github_read.read(list(args), 'json')[1]
                def permission(self, login):
                    return self.read("api", f"repos/{self.repo}/collaborators/{login}/permission")
        ''')
        body = one(found, line=9)
        self.assertEqual((body['kind'], body['json'], body['via']),
                         ('issue', ['number', 'title', 'body'], 'read_issue(), read helper, --kind issue'))
        self.assertEqual(one(found, line=10)['json'], ['labels'])
        permission = one(found, group='rest')
        self.assertEqual((permission['line'], permission['signature']),
                         (16, 'api GET repos/{owner}/{repo}/collaborators/{n}/permission'))

    def test_docstrings_comments_and_prompt_strings(self):
        found = scan('policy.py', '''
            """`--meta` is `gh pr view --json labels,files`."""
            # gh pr diff is read by the caller
            HINT = "Run gh pr ready <PR> when review passes."
        ''')
        self.assertEqual(reasons(found), {(1, 'docstring'), (2, 'comment')})
        ready = one(found, signature='pr ready')
        self.assertEqual((ready['line'], ready['context']), (3, 'text'))


class MarkdownTests(unittest.TestCase):
    def test_code_fences_spans_and_prose(self):
        found = scan('SKILL.md', '''
            Needs `gh` and `jq`.

            Owner defaults to `$(gh repo view --json owner -q .owner.login)`.
            Hydrate through `super-board-github-read.py --kind issue --
            issue view <N> --json number,title,body`.

            ```bash
            gh pr view <PR> --json comments \\
              --jq '[.comments[] | select(.body | contains("x"))] | last'
            ```

            ```
            ├─ Bash(gh auth status). Signed in → continue.
            └─ New → gh project create --owner <o> --title "<name>", link it to the repo
            ```

            Allow `"Bash(gh pr merge:*)"`. Symptom: gh auth expired or network blip.
            Never `gh ... edit`.
        ''')
        self.assertEqual(one(found, signature='repo view')['jq'], '.owner.login')
        helper = one(found, signature='issue view')
        self.assertEqual((helper['line'], helper['kind'], helper['json']), (4, 'issue', ['number', 'title', 'body']))
        view = one(found, signature='pr view')
        self.assertEqual((view['line'], view['json'], view['context']), (8, ['comments'], 'doc'))
        self.assertEqual(one(found, signature='auth status')['line'], 13)
        self.assertEqual(one(found, signature='project create')['flags'], ['--owner', '--title'])
        self.assertEqual(one(found, signature='pr merge')['line'], 17)
        self.assertEqual(one(found, signature='auth')['line'], 17, 'an unknown verb in prose is not invented')
        self.assertEqual(reasons(found), {(1, 'not a command'), (18, 'not a command')})
        self.assertEqual(len(found.sites), 7)


class CommandTests(unittest.TestCase):
    def test_rest_paths_and_methods(self):
        self.assertEqual(inv.rest_path('repos/{owner}/{repo}/issues/<N>/comments'), 'repos/{owner}/{repo}/issues/{n}/comments')
        self.assertEqual(inv.rest_path('"repos/{self.repo}/issues/{number}/comments?per_page=100"'),
                         'repos/{owner}/{repo}/issues/{n}/comments')
        self.assertEqual(inv.rest_path("'repos/{owner}/{repo}/pulls?head=<o>:<b>&state=all'"), 'repos/{owner}/{repo}/pulls?head&state')
        self.assertEqual(inv.analyze(['api', 'repos/o/r/issues/7/labels', '-f', 'labels[]=qa'])['method'], 'POST')
        self.assertEqual(inv.analyze(['api', '-XDELETE', 'repos/o/r/issues/7/labels/qa'])['signature'],
                         'api DELETE repos/{owner}/{repo}/issues/{n}/labels/qa')
        self.assertEqual(inv.rest_path('repos/{repo}/labels?per_page=100'), 'repos/{owner}/{repo}/labels')
        self.assertEqual(inv.rest_path('repos/<owner>/<repo>'), 'repos/{owner}/{repo}')
        self.assertFalse(inv.analyze(['api', 'rate_limit', '--jq', '.resources.core.remaining'])['write'])

    def test_graphql_shapes(self):
        self.assertEqual(inv.gql_shape('{viewer{login}}'), ('query', 'viewer{login}', False))
        op, shape, projects = inv.gql_shape('mutation($t:ID!){resolveReviewThread(input:{threadId:$t}){thread{isResolved}}}')
        self.assertEqual((op, shape, projects), ('mutation', 'resolveReviewThread{thread}', False))
        self.assertEqual(inv.gql_shape('query($o:String!){repository(owner:$o,name:"x"){a:issues(first:1){nodes{number}} pullRequest(number:1){state}}}')[1],
                         'repository{issues pullRequest}')

    def test_what_is_not_a_command(self):
        self.assertIsNone(inv.analyze(['calls', 'share', 'a', 'bucket']))
        self.assertIsNone(inv.analyze(['issue', '...', 'add-label']))
        self.assertEqual(inv.analyze(['issue', 'view', '"$N"', '>', '/dev/null', '2>&1'])['flags'], [])
        self.assertEqual(inv.analyze(['pr'])['signature'], 'pr')


class RepositoryTests(unittest.TestCase):
    """The committed inventory against this checkout."""

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'docs/fork/forge-inventory.json').read_text(encoding='utf-8'))

    def test_committed_inventory_is_current(self):
        result = subprocess.run([sys.executable, str(TOOL), '--check'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_every_command_has_an_answer_and_no_line_is_unparsed(self):
        self.assertEqual(self.data['missing_answers'], [])
        self.assertEqual(self.data['unused_answers'], [])
        self.assertNotIn('unparsed', self.data['skipped_lines'])
        self.assertEqual(self.data['call_sites'], len(self.data['sites']))

    def test_the_safety_gate_calls_are_listed(self):
        sites = {(s['file'], s['signature']): s for s in self.data['sites'] if s['context'] == 'exec'}
        merge = sites[('scripts/super-board-merge-gate.sh', 'pr merge')]
        self.assertLessEqual({'--squash', '--delete-branch', '--match-head-commit'}, set(merge['flags']))
        approval = {sig for (path, sig) in sites if path == 'scripts/super-board-approval.py'}
        self.assertEqual(approval, {'api GET repos/{owner}/{repo}/collaborators/{n}/permission',
                                    'api GET repos/{owner}/{repo}/issues/{n}/comments',
                                    'api graphql query repository{defaultBranchRef pullRequest}'})
        self.assertIn(('scripts/super-board-card.sh', 'api graphql mutation updateProjectV2ItemFieldValue{projectV2Item}'), sites)


class CheckTests(unittest.TestCase):
    """--write and --check on a tiny tree."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for folder in ('scripts', 'hooks', 'workflows', 'skills', 'fork-tools', 'docs/fork'):
            (self.root / folder).mkdir(parents=True)
        (self.root / 'VERSION').write_text('9.9.9\n')
        (self.root / 'scripts/x.sh').write_text('gh pr view "$PR" --json state\n')
        self.answers = self.root / 'fork-tools/forge-answers.json'
        self.answers.write_text(json.dumps({'answers': {'pr view': {'handling': 'shim', 'gitea': 'GET pulls/{index}'}}}))

    def tearDown(self):
        self.temp.cleanup()

    def run_tool(self, mode):
        return subprocess.run([sys.executable, str(TOOL), mode, '--root', str(self.root)], capture_output=True, text=True)

    def test_write_then_check_then_drift(self):
        doc = self.root / 'docs/fork/forge-inventory.md'
        doc.write_text('# Forge inventory\n\nHand-written note.\n')
        self.assertEqual(self.run_tool('--check').returncode, 1, 'nothing generated yet')
        self.assertEqual(self.run_tool('--write').returncode, 0)
        self.assertEqual(self.run_tool('--check').returncode, 0)
        text = doc.read_text()
        self.assertIn('Hand-written note.', text)
        self.assertIn('| `gh pr view` | 1 / 0 / 0 | no | --json | state | shim | GET pulls/{index} |', text)
        doc.write_text(text + '\nA later hand-written section.\n')
        self.assertEqual(self.run_tool('--check').returncode, 0, 'text outside the generated block is free')
        (self.root / 'scripts/x.sh').write_text('\ngh pr view "$PR" --json state\n')
        stale = self.run_tool('--check')
        self.assertEqual(stale.returncode, 1)
        self.assertIn('stale', stale.stderr)
        self.assertEqual(self.run_tool('--write').returncode, 0)
        self.assertIn('A later hand-written section.', doc.read_text())

    def test_live_check_note_is_shown_with_the_answer(self):
        self.answers.write_text(json.dumps({'answers': {'pr view': {
            'handling': 'shim', 'gitea': 'GET pulls/{index}', 'live': 'Read back on a running Gitea.'}}}))
        self.assertEqual(self.run_tool('--write').returncode, 0)
        text = (self.root / 'docs/fork/forge-inventory.md').read_text()
        self.assertIn('| shim | GET pulls/{index} **Live:** Read back on a running Gitea. |', text)
        data = json.loads((self.root / 'docs/fork/forge-inventory.json').read_text())
        self.assertEqual(data['commands'][0]['live'], 'Read back on a running Gitea.')

    def test_new_command_without_an_answer_fails(self):
        (self.root / 'scripts/y.sh').write_text('gh pr merge "$PR" --squash\n')
        result = self.run_tool('--write')
        self.assertEqual(result.returncode, 1)
        self.assertIn('no Gitea answer for: gh pr merge', result.stderr)

    def test_unexplained_line_fails(self):
        (self.root / 'scripts/z.sh').write_text('echo "gh pr merge did not run"\n')
        result = self.run_tool('--write')
        self.assertEqual(result.returncode, 1)
        self.assertIn('looks like a gh command but was not parsed: scripts/z.sh:1', result.stderr)


if __name__ == '__main__':
    unittest.main()
