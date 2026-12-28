"""Verify saved and live chat visualizations with local fixtures and a stubbed Plotly loader.

Build first: npm --prefix frontend run build
Run: python -m evals.check_chat_results_browser
"""
import shutil
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

from evals.check_live_progress_browser import Handler

SESSION = 'progress-fixture'  # The session exposed by Handler.
PREFIX = 'outputs/python_exec/abcd/'
# Tab title, filename, content and a mark created by the expected viewer.
RESULTS = [
    ('PCA', 'cohort_pcoa.plotly.json', '{"data":[{"x":[1],"y":[2]}]}', '.plotly-host[data-points="1"]'),
    ('Tree', 'cohort_phylo.nwk', '(A:1,B:2);', '.phylo-svg'),
    ('Taxonomy', 'taxonomy_profile.tsv', 'name\trank\tcount\nA\tspecies\t5', '.sunburst-wedge'),
    ('Abundance', 'species_abundance_matrix.tsv', 'sample_id\tA_a\tB_b\tC_c\tD_d\nS1\t1\t2\t3\t4', '.stacked-seg'),
    ('Variants', 'variant_risk_report.tsv', 'position\talt\n3\tX', '.variant-lollipop'),
    ('Coverage', 'segments.tsv', 'segment\tmean_depth\nS1\t25', '.coverage-fill'),
    ('QC report', 'qc_summary_report.html', '<h1>QC fixture</h1>', 'iframe.preview-html-frame'),
    ('AMR', 'amr_hits.tsv', 'sample\tvalue\nA\t1\nB\t2', '.table-explorer'),
]
CONTENTS = {PREFIX + name: body for _, name, body, _ in RESULTS}


def saved_history(server):
    artifacts = [{'path': PREFIX + 'script.py', 'kind': 'code'}]
    for path, body in CONTENTS.items():
        artifacts.append({'path': path, 'workspace_path': path, 'name': path.split('/')[-1],
                          'kind': 'config' if path.endswith('.json') else 'file', 'size': len(body)})
    # Session-wide lists include outputs from other runs, even on a text-only follow-up.
    files = [*artifacts, {'path': 'outputs/older/unrelated.tsv'}, {'path': 'uploads/input.csv'}]
    server.history = {SESSION: []}
    server.runs, server.events = [], {}
    # Duplicate records, uploads and reports over the size limit do not create tabs.
    outputs = [*artifacts, artifacts[1], {'path': 'uploads/input.csv'},
               {'path': PREFIX + 'large.html', 'size': 16 * 1024 * 1024}]
    for prompt, answer, items in [('Show the PCA and tree', 'Ready.', outputs), ('Thanks', 'Welcome.', [])]:
        result = {'session_id': SESSION, 'answer': answer, 'status': 'ok', 'artifacts': items,
                  'messages': [{'role': 'user', 'content': prompt}], 'files': files, 'workspace_files': files}
        server.history[SESSION].extend([{'role': 'user', 'text': prompt},
                                        {'role': 'assistant', 'text': answer, 'result': result}])
        server.runs.append({'run_id': f'run-{len(server.runs)}', 'session_id': SESSION,
                            'status': 'succeeded', 'result': result})
    return files


def check_page(page, origin, files):
    reads, errors = [], []

    def intercept(route):
        url = urlparse(route.request.url)
        if url.hostname == 'cdn.jsdelivr.net' and url.path.endswith('/plotly.min.js'):
            return route.fulfill(content_type='application/javascript', body=(
                'window.Plotly = {newPlot(el, data) { el.dataset.points = data[0].x.length; }};'))
        if not route.request.url.startswith(origin):
            return route.abort()
        if url.path == '/run' and route.request.method == 'POST':
            return route.fulfill(json={'run_id': 'live', 'status': 'queued'})
        if route.request.method != 'GET':
            return route.abort()
        if url.path == '/runs/live/events':
            records = [{'path': PREFIX + 'amr_hits.tsv'}, {'path': PREFIX + 'segments.tsv'}]
            result = {'session_id': SESSION, 'answer': 'Ready.', 'artifacts': [],
                      'messages': [{'role': 'user', 'content': 'Show coverage'}],
                      'evidence': {'outputs': [{'tool': 'pipeline_shell', 'output_records': records}]}}
            return route.fulfill(json={'run': {'run_id': 'live', 'status': 'succeeded', 'result': result},
                                       'events': []})
        if url.path == '/workspace':
            return route.fulfill(json={'workspace': {'files': files}})
        if url.path == '/workspace/file':
            query = parse_qs(url.query)
            assert query['session_id'] == [SESSION]
            path = query['path'][0]
            reads.append(path)
            return route.fulfill(body=CONTENTS[path], content_type='text/plain')
        route.continue_()

    page.route('**/*', intercept)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(origin)
    panel = page.locator('section.chat-results')
    tabs = panel.locator('.chat-results-tabs [role=tab]')
    body = panel.locator('.inline-preview-body')
    expect(panel).to_have_count(1)
    expect(tabs).to_have_text([item[0] for item in RESULTS])
    assert panel.locator('.chat-results-heading').evaluate('el => el.scrollWidth <= el.clientWidth')
    for index, (title, name, _, selector) in enumerate(RESULTS):
        tab = tabs.nth(index)
        if index == 1:
            tabs.first.press('ArrowRight')
            expect(tab).to_be_focused()
        elif index:
            tab.click()
        expect(tab).to_have_attribute('aria-selected', 'true')
        expect(body.locator(selector).first).to_be_visible()
        assert reads == list(CONTENTS)[:index + 1], (title, reads)
        link = panel.get_by_role('link', name='Download result')
        query = parse_qs(urlparse(link.get_attribute('href')).query)
        assert query == {'session_id': [SESSION], 'path': [PREFIX + name], 'download': ['1']}
        if title == 'Taxonomy':
            panel.get_by_role('tab', name='Table', exact=True).click()
            expect(body.locator('.table-explorer')).to_be_visible()
        if title == 'QC report':
            expect(body.locator('iframe')).to_have_attribute('sandbox', 'allow-scripts')
            expect(body.frame_locator('iframe').locator('h1')).to_have_text('QC fixture')
            panel.get_by_role('tab', name='Source', exact=True).click()
            expect(body.locator('pre')).to_have_text('<h1>QC fixture</h1>')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), title

    body.get_by_label('Filter table rows').fill('B')
    expect(body.locator('tbody tr')).to_have_count(1)
    toggle = panel.locator('.chat-results-toggle')
    toggle.click()
    expect(toggle).to_have_attribute('aria-expanded', 'false')
    expect(body).to_be_hidden()
    toggle.click()
    expect(body.locator('.table-explorer')).to_be_visible()
    panel.get_by_label('Full screen', exact=True).click()
    expect(panel.get_by_label('Exit full screen')).to_be_visible()
    page.keyboard.press('Escape')
    expect(panel.get_by_label('Full screen', exact=True)).to_be_visible()
    panel.get_by_label('Open in Workspace').click()
    expect(page.locator('.preview-modal .table-explorer')).to_be_visible()
    expect(page.locator('.preview-modal-title strong')).to_have_text('amr_hits.tsv')
    page.get_by_label('Close preview').click()
    expect(page.locator('.preview-modal')).to_be_hidden()
    expect(tabs.last).to_have_attribute('aria-selected', 'true')
    expect(body.locator('.table-explorer')).to_be_visible()
    expect(panel.get_by_label('Open in Workspace')).to_be_focused()
    tabs.last.press('ArrowRight')
    expect(tabs.first).to_be_focused()
    expect(tabs.first).to_have_attribute('aria-selected', 'true')
    expect(body.locator(RESULTS[0][-1])).to_be_visible()
    # A new reply can reference pipeline outputs without adding a local artifact.
    composer = page.get_by_label('Message Pipeline2Agent')
    composer.fill('Show coverage')
    composer.press('Enter')
    expect(panel).to_have_count(2)
    panel.last.scroll_into_view_if_needed()
    expect(panel.last.locator('.chat-results-tabs [aria-selected=true]')).to_have_text('Coverage')
    expect(panel.last.locator('.coverage-fill')).to_be_visible()
    expect(panel.first.locator('.chat-results-tabs [aria-selected=true]')).to_have_text('PCA')
    expect(composer).to_be_editable()
    assert not errors, errors


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    files = saved_history(server)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=shutil.which('google-chrome'), headless=True,
                                                 args=['--no-sandbox', '--no-proxy-server'])
            for width in (1440, 390, 320):
                page = browser.new_page(viewport={'width': width, 'height': 950})
                if width == 390:
                    # Check the in-page fallback for browsers without the Fullscreen API.
                    page.add_init_script('Element.prototype.requestFullscreen = undefined')
                check_page(page, f'http://127.0.0.1:{server.server_port}/', files)
                page.close()
                print(f'Saved and live interactive chat results at {width}px: ok')
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(2)


if __name__ == '__main__':
    main()
