"""Real Chromium, isolated static server, mocked API; no database or external calls."""
import threading
import unittest
from datetime import date, timedelta
from functools import partial
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

FRONTEND = Path(__file__).resolve().parents[1] / 'frontend'
TOURS = [{'id': n, 'name': name, 'destination': destination, 'category': 'Nature',
          'description': 'Experiencia de prueba.', 'duration_days': 7,
          'price_is_demo': True, 'base_price': None, 'image_url': '',
          'itinerary': [{'day': 1, 'title': 'Llegada', 'description': 'Llegada de prueba'}]}
         for n, (name, destination) in enumerate([
             ('Patagonia Austral', 'Patagonia'), ('Desierto de Atacama', 'Atacama'),
             ('Torres del Paine', 'Torres del Paine'), ('Archipiélago de Chiloé', 'Chiloé'),
             ('Salar de Uyuni', 'Uyuni'), ('Cusco y Valle Sagrado', 'Cusco'),
             ('Cataratas del Iguazú', 'Iguazú')], 1)]
TOURS[0]['translations'] = {
    'en': {'name': 'Southern Patagonia', 'description': 'Landscapes, glaciers and parks in the far south.'},
    'pt': {'name': 'Patagônia Austral', 'description': 'Paisagens, geleiras e parques do extremo sul.'},
}

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

class FrontendBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(FRONTEND)))
        cls.addClassCleanup(cls.server.server_close)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)
        cls.base_url = f'http://127.0.0.1:{cls.server.server_port}'
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser = cls.pw.chromium.launch(headless=True)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.context = self.browser.new_context(viewport={'width': 1440, 'height': 900}, locale='es-CL', service_workers='block')
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.page.set_default_timeout(10000)
        self.errors, self.posts = [], []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.route('**/*', self.handle_request)

    def tearDown(self):
        self.assertEqual(self.errors, [], f'Errores JavaScript: {self.errors}')

    def handle_request(self, route):
        request = route.request
        parsed = urlsplit(request.url)
        if parsed.scheme != 'http' or parsed.netloc != urlsplit(self.base_url).netloc:
            route.abort()
            return
        path, method = parsed.path, request.method
        if path.startswith('/api/'):
            if path == '/api/public-config' and method == 'GET':
                route.fulfill(status=200, json={'whatsapp_phone_number': None})
            elif path == '/api/tours' and method == 'GET':
                route.fulfill(status=200, json=TOURS)
            elif path.startswith('/api/tours/') and method == 'GET':
                tour = next((t for t in TOURS if str(t['id']) == path.rsplit('/', 1)[1]), None)
                route.fulfill(status=200 if tour else 404, json=tour or {'detail': 'No encontrado'})
            elif path in ('/api/tour-inquiries', '/api/journey') and method == 'POST':
                self.posts.append({'path': path, 'data': request.post_data_json})
                route.fulfill(status=201, json={'inquiry_id': 123, 'request_id': 456, 'status': 'QUOTE_PENDING_HITL'})
            elif path.startswith('/api/operator/'):
                route.fulfill(status=401, json={'detail': 'No autenticado'})
            else:
                route.fulfill(status=404, json={'detail': 'Mock no configurado'})
        else:
            route.continue_()

    def open_page(self, path):
        self.page.goto(self.base_url + path, wait_until='domcontentloaded')

    def home(self):
        self.open_page('/?lang=es')
        expect(self.page.locator('#api-tour-grid .catalog-card')).to_have_count(len(TOURS))

    def test_catalog(self):
        self.home()
        expect(self.page.locator('#api-tour-grid .catalog-card-title').first).to_have_text('Patagonia Austral')

    def test_languages(self):
        self.home()
        for lang, label in [('en', 'Ask about this tour'), ('es', 'Consultar por este tour'), ('pt', 'Consultar este tour')]:
            self.page.locator('#language-picker').select_option(lang)
            expect(self.page.locator('html')).to_have_attribute('lang', lang)
            expect(self.page.locator('#api-tour-grid .catalog-button').first).to_have_text(label)

    def test_inquiry(self):
        self.home()
        self.page.locator('#api-tour-grid .catalog-button').first.click()
        dialog = self.page.locator('#tour-inquiry-dialog')
        expect(dialog).to_be_visible()
        expect(self.page.locator('#tour-inquiry-selected')).to_have_text('Patagonia Austral')
        for id, value in [('first-name', 'Cliente'), ('last-name', 'Prueba'), ('email', 'demo@example.com'), ('message', 'Consulta automatizada de prueba.')]:
            self.page.locator('#tour-inquiry-' + id).fill(value)
        dialog.locator('input[name="consent"]').check()
        self.page.locator('#tour-inquiry-submit').click()
        expect(self.page.locator('#tour-inquiry-success')).to_be_visible()
        self.assertEqual(len(self.posts), 1)
        self.assertEqual(self.posts[0]['data']['tour_name'], 'Patagonia Austral')
        self.assertEqual(self.posts[0]['data']['language'], 'es')
        self.assertTrue(self.posts[0]['data']['consent'])

    def test_map_selector_without_leaflet(self):
        self.home()
        selector = self.page.locator('#map-destination-select')
        expect(selector.locator('option')).to_have_count(14)
        selector.select_option('Atacama')
        detail = self.page.locator('#map-destination-details')
        expect(detail.locator('h3')).to_have_text('Desierto de Atacama')
        detail.locator('button').click()
        expect(self.page.locator('#tour-inquiry-dialog')).to_be_visible()
        expect(self.page.locator('#tour-inquiry-selected')).to_have_text('Desierto de Atacama')

    def test_map_language_reset(self):
        self.home()
        self.page.locator('#language-picker').select_option('pt')
        self.page.locator('#map-destination-select').select_option('Patagonia')
        href = self.page.locator('#map-destination-details a').get_attribute('href')
        self.assertIn('destination=Patagonia', href)
        self.assertIn('lang=pt', href)
        self.page.locator('#map-reset').click()
        expect(self.page.locator('#map-destination-select')).to_have_value('')

    def test_mobile_menu(self):
        self.page.set_viewport_size({'width': 390, 'height': 844})
        self.home()
        toggle = self.page.locator('#menu-toggle')
        toggle.click()
        expect(toggle).to_have_attribute('aria-expanded', 'true')
        self.page.keyboard.press('Escape')
        expect(toggle).to_have_attribute('aria-expanded', 'false')

    def test_journey_validation(self):
        self.open_page('/design.html?lang=es')
        self.page.locator('#next').click()
        expect(self.page.locator('#result .error')).to_be_visible()
        expect(self.page.locator('.progress')).to_have_attribute('aria-valuenow', '1')
        self.assertEqual(self.posts, [])

    def test_journey_complete(self):
        self.open_page('/design.html?lang=es')
        self.page.locator('input[name="destinations"][value="Patagonia"]').check()
        self.page.locator('#next').click()
        expect(self.page.locator('.progress')).to_have_attribute('aria-valuenow', '2')
        expect(self.page.locator('.step.active h3')).to_be_focused()
        start = date.today() + timedelta(days=30)
        self.page.locator('#travel-start-date').fill(start.isoformat())
        self.page.locator('#travel-end-date').fill((start + timedelta(days=6)).isoformat())
        self.page.locator('#next').click()
        self.page.locator('input[name="travel_motives"][value="Nature"]').check()
        self.page.locator('#next').click()
        self.page.locator('input[name="include_accommodation"][value="false"]').check()
        self.page.locator('#next').click()
        for id, value in [('first-name', 'Cliente'), ('last-name', 'Prueba'), ('email', 'demo@example.com'), ('origin', 'Chile')]:
            self.page.locator('#' + id).fill(value)
        self.page.locator('#journey-form input[name="consent"]').check()
        self.page.locator('#send').click()
        expect(self.page.locator('#result .success')).to_be_visible()
        self.assertEqual(len(self.posts), 1)
        payload = self.posts[0]['data']
        self.assertEqual(payload['destinations'], ['Patagonia'])
        self.assertEqual(payload['duration_days'], 7)
        self.assertTrue(payload['consent'])

    def test_operator_login_screen(self):
        self.open_page('/operator.html')
        expect(self.page.locator('#login-panel')).to_be_visible()
        expect(self.page.locator('#operator-dashboard')).to_be_hidden()

    def test_responsive(self):
        for path in ['/?lang=es', '/design.html?lang=es', '/operator.html']:
            for width in [320, 375, 430, 768, 1024, 1440]:
                with self.subTest(path=path, width=width):
                    self.page.set_viewport_size({'width': width, 'height': 900})
                    self.open_page(path)
                    if path.startswith('/?'):
                        expect(self.page.locator('#api-tour-grid .catalog-card')).to_have_count(len(TOURS))
                    dimensions = self.page.evaluate('''() => ({viewport:document.documentElement.clientWidth,page:document.documentElement.scrollWidth})''')
                    self.assertLessEqual(dimensions['page'], dimensions['viewport'] + 1, str(dimensions))

    @unittest.skipUnless((FRONTEND / 'tour.html').exists(), 'Etapa 16 aún no aplicada')
    def test_tour_detail(self):
        self.home()
        self.page.locator('#api-tour-grid .catalog-detail-link').first.click()
        expect(self.page.locator('#tour-name')).to_have_text('Patagonia Austral')
        expect(self.page.locator('#tour-itinerary li')).to_have_count(1)
        for lang, name, description in [
            ('es', 'Patagonia Austral', 'Experiencia de prueba.'),
            ('en', 'Southern Patagonia', 'Landscapes, glaciers and parks in the far south.'),
            ('pt', 'Patagônia Austral', 'Paisagens, geleiras e parques do extremo sul.'),
        ]:
            self.page.locator('#language-picker').select_option(lang)
            expect(self.page.locator('html')).to_have_attribute('lang', lang)
            expect(self.page.locator('#tour-name')).to_have_text(name)
            expect(self.page.locator('#tour-description')).to_have_text(description)
        self.page.locator('#tour-inquire').click()
        expect(self.page.locator('#tour-inquiry-dialog')).to_be_visible()
        expect(self.page.locator('#tour-inquiry-selected')).to_have_text('Patagônia Austral')

    def test_archived_tour_detail_404(self):
        self.open_page('/tour.html?id=999&lang=pt')
        expect(self.page.locator('#tour-status')).to_have_text(
            'Este tour está indisponível. Volte ao catálogo.'
        )
        expect(self.page.locator('#tour-content')).to_be_hidden()

if __name__ == '__main__':
    unittest.main(verbosity=2)
