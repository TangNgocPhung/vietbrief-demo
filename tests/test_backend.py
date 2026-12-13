import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile

from inference import DemoError, ModelService, clean_text
from model_bootstrap import (
    discover_checkpoints,
    extract_archives,
    normalize_gdrive_folder_url,
    safe_extract_zip,
)
import server as demo_server


class BackendTests(unittest.TestCase):
    def test_input_validation_before_loading(self):
        service = ModelService()
        for text, key, status in [(' ', 'mt5', 400), ('a' * 200001, 'mt5', 413), ('abc', 'bad', 400), ('...', 'mt5', 400), ('abc', [], 400)]:
            with self.subTest(text=str(text)[:12], key=key):
                with self.assertRaises(DemoError) as caught:
                    service.summarize(text, key)
                self.assertEqual(caught.exception.status, status)

    def test_unevaluated_checkpoint_is_unavailable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            best = root / 'best'
            best.mkdir()
            for filename in ('config.json', 'model.safetensors', 'spiece.model'):
                (best / filename).touch()
            config = root / 'models.json'
            config.write_text(json.dumps({'mt5': str(best)}))
            service = ModelService(config)
            with patch.dict('os.environ', {'MT5_CHECKPOINT': ''}):
                self.assertIn('test_info', service.model_status('mt5')['reason'])
                (root / 'test_info.json').write_text('{}')
                with patch('importlib.util.find_spec', return_value=object()):
                    self.assertTrue(service.model_status('mt5')['available'])

    def test_missing_config_and_lock(self):
        service = ModelService(Path('not-present-models.json'))
        with patch.dict('os.environ', {'MT5_CHECKPOINT': '', 'VIT5_CHECKPOINT': '', 'NLP_MODEL_ROOT': ''}):
            self.assertFalse(service.status()['models']['mt5']['available'])
        service.lock.acquire()
        try:
            with self.assertRaises(DemoError) as caught:
                service.summarize('Bài báo có nội dung.', 'mt5')
            self.assertEqual(caught.exception.status, 429)
        finally:
            service.lock.release()

    def test_normalization_matches_notebook(self):
        self.assertEqual(clean_text('Hà Nội\u200b\n   đẹp'), 'Hà Nội đẹp')

    def test_gdrive_folder_url_normalization(self):
        folder_id, url = normalize_gdrive_folder_url(
            'https://drive.google.com/drive/u/0/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz012345?usp=sharing'
        )
        self.assertEqual(folder_id, '1AbCdEfGhIjKlMnOpQrStUvWxYz012345')
        self.assertEqual(url, 'https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz012345')
        self.assertEqual(
            normalize_gdrive_folder_url('1AbCdEfGhIjKlMnOpQrStUvWxYz012345')[1],
            'https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz012345',
        )
        with self.assertRaises(ValueError):
            normalize_gdrive_folder_url('not-a-drive-url')

    def test_multi_zip_extraction_and_checkpoint_discovery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            # Simulate split Google Drive export ZIPs (e.g. 003 and 004) merging into the same tree.
            with zipfile.ZipFile(root / 'drive-003.zip', 'w') as zf:
                zf.writestr('NLP_CuoiKy/pretrained/mt5/kaggle_run01/best/config.json', '{"model_type": "mt5"}')
                zf.writestr('NLP_CuoiKy/pretrained/mt5/kaggle_run01/best/model.safetensors', 'w')
                zf.writestr('NLP_CuoiKy/pretrained/mt5/kaggle_run01/best/spiece.model', 't')
                zf.writestr('NLP_CuoiKy/pretrained/mt5/kaggle_run04/best/config.json', '{"model_type": "mt5"}')
                zf.writestr('NLP_CuoiKy/pretrained/mt5/kaggle_run04/best/model.safetensors', 'w')
                zf.writestr('NLP_CuoiKy/pretrained/mt5/kaggle_run04/best/spiece.model', 't')
                zf.writestr('NLP_CuoiKy/pretrained/mt5/kaggle_run04/test_info.json', '{}')
            with zipfile.ZipFile(root / 'drive-004.zip', 'w') as zf:
                zf.writestr('NLP_CuoiKy/pretrained/vit5/kaggle_run04/best/config.json', '{"model_type": "t5", "_name_or_path": "VietAI/vit5-base"}')
                zf.writestr('NLP_CuoiKy/pretrained/vit5/kaggle_run04/best/pytorch_model.bin', 'w')
                zf.writestr('NLP_CuoiKy/pretrained/vit5/kaggle_run04/best/tokenizer.json', '{}')
                zf.writestr('NLP_CuoiKy/pretrained/vit5/kaggle_run04/test_info.json', '{}')

            count = extract_archives(root, remove_after=True)
            self.assertEqual(count, 2)
            found = discover_checkpoints(root)
            self.assertEqual(set(found.keys()), {'mt5', 'vit5'})
            self.assertIn('kaggle_run04', str(found['mt5']))
            self.assertIn('kaggle_run04', str(found['vit5']))

            service = ModelService(root / 'missing-models.json')
            service.set_discovered_paths(found)
            with patch.dict('os.environ', {'MT5_CHECKPOINT': '', 'VIT5_CHECKPOINT': '', 'NLP_MODEL_ROOT': ''}):
                with patch('importlib.util.find_spec', return_value=object()):
                    status = service.status()
                    self.assertTrue(status['models']['mt5']['available'])
                    self.assertTrue(status['models']['vit5']['available'])

    def test_zip_slip_is_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bad_zip = root / 'bad.zip'
            with zipfile.ZipFile(bad_zip, 'w') as zf:
                zf.writestr('../escape.txt', 'nope')
            with self.assertRaises(ValueError):
                safe_extract_zip(bad_zip, root / 'out')

    def test_http_cors_for_github_pages(self):
        class CorsTestHandler(demo_server.Handler):
            allowed_origins = demo_server.parse_allowed_origins('https://tangngocphung.github.io')

            def log_message(self, format, *args):
                pass

        httpd = demo_server.DemoHTTPServer(('127.0.0.1', 0), CorsTestHandler)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
            conn.request('OPTIONS', '/api/summarize', headers={'Origin': 'https://tangngocphung.github.io'})
            res = conn.getresponse()
            res.read()
            self.assertEqual(res.status, 204)
            self.assertEqual(res.getheader('Access-Control-Allow-Origin'), 'https://tangngocphung.github.io')

            conn.request('GET', '/api/status', headers={'Origin': 'https://tangngocphung.github.io'})
            res = conn.getresponse()
            data = json.loads(res.read().decode('utf-8'))
            self.assertEqual(res.status, 200)
            self.assertEqual(data['service'], 'vietbrief')
            self.assertEqual(res.getheader('Access-Control-Allow-Origin'), 'https://tangngocphung.github.io')

            conn.request(
                'POST',
                '/api/summarize',
                body=json.dumps({'text': '   ', 'model': 'mt5'}).encode('utf-8'),
                headers={
                    'Origin': 'https://tangngocphung.github.io',
                    'Content-Type': 'application/json',
                },
            )
            res = conn.getresponse()
            res.read()
            self.assertEqual(res.status, 400)
            self.assertEqual(res.getheader('Access-Control-Allow-Origin'), 'https://tangngocphung.github.io')

            conn.request(
                'POST',
                '/api/summarize',
                body=json.dumps({'text': 'Bài báo thử.', 'model': 'mt5'}).encode('utf-8'),
                headers={
                    'Origin': 'https://evil.example',
                    'Content-Type': 'application/json',
                },
            )
            res = conn.getresponse()
            res.read()
            self.assertEqual(res.status, 403)
            self.assertIsNone(res.getheader('Access-Control-Allow-Origin'))
            conn.close()
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == '__main__':
    unittest.main()
