import json, sys, tempfile, unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from loglens import analyze_file, analyze_lines, main, parse_line

class LogLensTests(unittest.TestCase):
    def test_parses_iso_timestamp_text_log(self):
        self.assertEqual(parse_line("2026-12-18T10:00:00Z ERROR database unavailable"),("ERROR","database unavailable"))
    def test_parses_bracket_timestamp_and_warn_alias(self):
        self.assertEqual(parse_line("[2026-12-18 10:00:00] WARN: disk almost full"),("WARNING","disk almost full"))
    def test_parses_jsonl_log(self):
        self.assertEqual(parse_line('{"severity":"error","message":"cache miss"}'),("ERROR","cache miss"))
    def test_unrecognized_and_malformed_json_are_unparsed(self):
        self.assertIsNone(parse_line("something happened"))
        self.assertIsNone(parse_line('{"level":"BOGUS","message":"x"}'))
        self.assertIsNone(parse_line("{broken json"))
    def test_counts_severities_and_blank_or_unparsed_lines(self):
        result=analyze_lines(["INFO startup","ERROR db down","\n","not a log"])
        self.assertEqual(result["severity_counts"],{"ERROR":1,"INFO":1})
        self.assertEqual(result["blank_lines"],1); self.assertEqual(result["unparsed_lines"],1)
        self.assertEqual(result["parsed_lines"],2)
    def test_top_errors_rank_by_frequency(self):
        result=analyze_lines(["ERROR timeout","CRITICAL timeout","ERROR refused","INFO ok"],top=1)
        self.assertEqual(result["top_errors"],[{"message":"timeout","count":2}])
    def test_only_error_levels_appear_in_top_errors(self):
        result=analyze_lines(["WARNING warning","INFO info","FATAL system down"])
        self.assertEqual(result["top_errors"],[{"message":"system down","count":1}])
    def test_top_limit_validation(self):
        with self.assertRaises(ValueError): analyze_lines([],top=0)
    def test_file_analysis_supports_jsonl_and_bom(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"app.jsonl"; path.write_text('\ufeff{"level":"info","msg":"ready"}\n',encoding="utf-8")
            result=analyze_file(path)
        self.assertEqual(result["severity_counts"],{"INFO":1})
    def test_cli_json_output(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"sample.log"; path.write_text("ERROR failed\n",encoding="utf-8")
            output=StringIO()
            with redirect_stdout(output): code=main([str(path),"--json"])
            self.assertEqual(code,0)
            self.assertEqual(json.loads(output.getvalue())["severity_counts"],{"ERROR":1})

if __name__=="__main__": unittest.main()
