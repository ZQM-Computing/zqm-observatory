"""Local user-file analysis stays offline and does not persist data."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from permit_intel.cli import main
from permit_intel.local_intake import analyze_local_files


def _text_pdf(lines):
    content = ("BT /F1 12 Tf 72 720 Td " +
               " 0 -18 Td ".join(f"({line}) Tj" for line in lines) +
               " ET").encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
         b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"),
        (f"<< /Length {len(content)} >>\nstream\n".encode("ascii") +
         content + b"\nendstream"),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n"
        f"{xref_offset}\n%%EOF\n".encode("ascii"))
    return bytes(pdf)


def _multi_page_pdf(pages):
    writer = PdfWriter()
    for lines in pages:
        reader = PdfReader(BytesIO(_text_pdf(lines)))
        writer.add_page(reader.pages[0])
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


class TestLocalIntake(unittest.TestCase):
    def test_selected_files_are_analyzed_without_database_or_network(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            rai_path = root / "request.txt"
            fee_path = root / "fee.md"
            rai_path.write_text(
                "Request for Additional Information\n"
                "Stormwater\n"
                "1. Please provide revised stormwater calculations "
                "demonstrating the proposed drainage basin and peak "
                "discharge.\n",
                encoding="utf-8")
            fee_path.write_text(
                "Fee receipt\nPayment receipt for application fee. "
                "Check received.\n",
                encoding="utf-8")

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                result = main([
                    "analyze-local", "--permit-id", "LOCAL-123",
                    str(rai_path), str(fee_path)])

            report = json.loads(stdout.getvalue())
            self.assertEqual(result, 0)
            self.assertEqual(report["permit_id"], "LOCAL-123")
            self.assertIn("not independently verified",
                          report["source_status"])
            self.assertEqual(report["collection"],
                             "No external source requests were made.")
            self.assertEqual(len(report["documents"]), 2)
            self.assertEqual(report["documents"][1]["classification"],
                             "fee_receipt")
            self.assertEqual(report["documents"][0]["rai_items_extracted"],
                             1)
            self.assertEqual(report["rai_items"][0]["source_file"],
                             "request.txt")
            self.assertEqual(report["rai_items"][0]["reconciliations"][0]
                             ["verdict"], "fee_only")

    def test_text_pdf_is_extracted_and_analyzed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "request.pdf"
            pdf_path.write_bytes(_multi_page_pdf([
                ["Cover page"],
                [
                    "Request for Additional Information",
                    "Stormwater",
                    "1. Please provide revised stormwater calculations "
                    "demonstrating the proposed drainage basin and peak "
                    "discharge.",
                ],
            ]))
            report = analyze_local_files([pdf_path], "LOCAL-PDF")
            self.assertEqual(report["documents"][0]["classification"],
                             "rai_letter")
            self.assertEqual(
                report["documents"][0]["text_extraction_method"],
                "pypdf text layer")
            self.assertEqual(report["documents"][0]["page_count"], 2)
            self.assertEqual(report["documents"][0]["rai_items_extracted"], 1)
            self.assertEqual(report["rai_items"][0]["source_pages"], [2])

    def test_pdf_without_text_fails_with_ocr_limit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "scan.pdf"
            pdf_path.write_bytes(_text_pdf([]))
            with self.assertRaisesRegex(ValueError, "require OCR"):
                analyze_local_files([pdf_path], "LOCAL-PDF")

    def test_encrypted_pdf_is_rejected_without_password_attempts(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "encrypted.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=72, height=72)
            writer.encrypt("test-password")
            with pdf_path.open("wb") as output:
                writer.write(output)
            with self.assertRaisesRegex(ValueError, "encrypted PDF"):
                analyze_local_files([pdf_path], "LOCAL-PDF")

    def test_database_argument_is_rejected_for_ephemeral_analysis(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "record.txt"
            source.write_text("A local document.", encoding="utf-8")
            db_path = root / "must-not-be-created.db"
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                result = main([
                    "--db", str(db_path), "analyze-local",
                    "--permit-id", "LOCAL-123", str(source)])
            self.assertEqual(result, 2)
            self.assertFalse(db_path.exists())
            self.assertIn("temporary in-memory database", stderr.getvalue())

    def test_unsupported_format_is_reported_without_reading_it(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            docx_path = Path(temp_dir) / "record.docx"
            docx_path.write_bytes(b"not parsed")
            with self.assertRaisesRegex(ValueError, "supported types"):
                analyze_local_files([docx_path], "LOCAL-123")

    def test_invalid_utf8_is_reported(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            text_path = Path(temp_dir) / "record.txt"
            text_path.write_bytes(b"\xff")
            with self.assertRaises(UnicodeDecodeError):
                analyze_local_files([text_path], "LOCAL-123")


if __name__ == "__main__":
    unittest.main()
