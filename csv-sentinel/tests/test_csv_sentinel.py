import io, json, sys, tempfile, unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from csv_sentinel import analyze_file, analyze_stream, main

class CsvSentinelTests(unittest.TestCase):
    def test_clean_csv_passes(self):
        result=analyze_stream(io.StringIO("id,email\n1,a@example.com\n2,b@example.com\n"),["id","email"])
        self.assertTrue(result["ok"]); self.assertEqual(result["record_count"],2); self.assertEqual(result["issues"],0)
    def test_missing_required_column_is_reported(self):
        result=analyze_stream(io.StringIO("id,name\n1,Ada\n"),["id","email"])
        self.assertEqual(result["missing_required_columns"],["email"]); self.assertFalse(result["ok"])
    def test_blank_cells_are_reported_with_line_and_column(self):
        result=analyze_stream(io.StringIO("id,email\n1,\n"))
        self.assertEqual(result["blank_rows"],[{"line":2,"columns":["email"]}])
    def test_duplicate_rows_are_detected_case_and_space_insensitively(self):
        result=analyze_stream(io.StringIO("id,name\n1,Ada\n 1 , ada \n"))
        self.assertEqual(result["duplicate_rows"],[{"line":3,"first_seen_line":2}])
    def test_malformed_column_count_is_reported(self):
        result=analyze_stream(io.StringIO("id,name\n1,Ada\n2,Bea,extra\n"))
        self.assertEqual(result["malformed_rows"][0]["expected_columns"],2)
        self.assertEqual(result["malformed_rows"][0]["actual_columns"],3)
    def test_duplicate_headers_are_reported(self):
        result=analyze_stream(io.StringIO("id,id\n1,2\n"))
        self.assertEqual(result["duplicate_headers"],["id"])
    def test_utf8_bom_file_is_supported(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"bom.csv"; path.write_text("\ufeffid,name\n1,Ada\n",encoding="utf-8")
            result=analyze_file(path)
        self.assertEqual(result["headers"],["id","name"]); self.assertTrue(result["ok"])
    def test_empty_file_is_handled(self):
        result=analyze_stream(io.StringIO(""),["id"])
        self.assertEqual(result["headers"],[]); self.assertIn("id",result["missing_required_columns"])
    def test_cli_json_and_exit_code(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"clean.csv"; path.write_text("id,email\n1,a@example.com\n",encoding="utf-8")
            output=StringIO()
            with redirect_stdout(output): code=main([str(path),"--required-column","id","--json"])
            self.assertEqual(code,0); self.assertTrue(json.loads(output.getvalue())["ok"])
    def test_cli_nonzero_on_data_quality_findings(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"bad.csv"; path.write_text("id,email\n1,\n",encoding="utf-8")
            self.assertEqual(main([str(path)]),1)

if __name__=="__main__": unittest.main()
