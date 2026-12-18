import json, sys, threading, unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from api_pulse import check_url, main

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path=="/ok" else (302 if self.path=="/redirect-like" else 503))
        self.end_headers()
        self.wfile.write(b"health response")
    def log_message(self,*_args): pass

class ApiPulseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(timeout=2)
    def test_successful_endpoint_reports_status_and_latency(self):
        result=check_url(self.base+"/ok")
        self.assertTrue(result.ok); self.assertEqual(result.status_code,200)
        self.assertGreaterEqual(result.elapsed_ms,0); self.assertIsNone(result.error)
    def test_server_error_is_unhealthy_but_has_status(self):
        result=check_url(self.base+"/down")
        self.assertFalse(result.ok); self.assertEqual(result.status_code,503)
    def test_redirect_status_is_reachable(self):
        result=check_url(self.base+"/redirect-like")
        self.assertTrue(result.ok); self.assertEqual(result.status_code,302)
    def test_rejects_non_http_scheme(self):
        result=check_url("file:///etc/passwd")
        self.assertFalse(result.ok); self.assertIsNone(result.status_code)
        self.assertIn("http://",result.error)
    def test_rejects_embedded_credentials(self):
        result=check_url("http://user:secret@example.com")
        self.assertFalse(result.ok); self.assertIn("credentials",result.error)
    def test_rejects_invalid_timeout(self):
        result=check_url(self.base+"/ok",timeout=0)
        self.assertFalse(result.ok); self.assertIn("Timeout",result.error)
    def test_cli_json_and_exit_code(self):
        output=StringIO()
        with redirect_stdout(output): code=main([self.base+"/ok","--json"])
        self.assertEqual(code,0); self.assertEqual(json.loads(output.getvalue())[0]["status_code"],200)
    def test_cli_returns_failure_when_any_endpoint_is_unhealthy(self):
        output=StringIO()
        with redirect_stdout(output): code=main([self.base+"/ok",self.base+"/down","--json"])
        self.assertEqual(code,1)

if __name__=="__main__": unittest.main()
