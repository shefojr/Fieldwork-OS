"""Run offline from the project root using python -m evaluations.fieldwork_checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from types import SimpleNamespace as NS
from app.frontend.archive import Archive
from app.agents.fieldwork_passages import passages,reason,is_forecast
from app.agents.writer import matches,WriterAgent
from app.frontend.report_pdf import make_pdf

def example(q="What influences wages?"):
    quote="Employee wages rose in the observed sample."
    return dict(question=q, plan={"tasks":[]},research=dict(sources=[dict(source_id="S1",title="Survey",url="https://example.org/study",content=quote)]),
                analysis=dict(claims=[dict(claim_id="C1",statement=quote,evidence=[dict(source_id="S1",quote=quote)])]),
                verification=dict(decisions=[dict(claim_id="C1",verdict="supported",reasoning="Matches the quote.")]))
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.db=Archive(self.root/"trial.sqlite3")

    def test_reopen(self):
        x=example("How do salaries vary? أجور")
        i=self.db.save(x)
        self.assertEqual(Archive(self.db.path).load(i),(x,None,None))

    def test_roundtrip_pdf(self):
        x=example()
        report=WriterAgent().write(x)
        pdf=make_pdf(report,x)
        self.assertTrue(pdf.startswith(b"%PDF-") and pdf.strip().endswith(b"%%EOF"))
        i=self.db.save(x,report,pdf)
        self.db.save(x)
        self.assertEqual(Archive(self.db.path).load(i),(x,report,pdf))
        self.assertEqual(len(self.db.entries()),1)
        self.db.save(x,"updated")
        self.assertIsNone(self.db.load(i)[2])

    def test_literal_search(self):
        self.db.save(example("100% growth isn't certain"))
        self.db.save(example())
        self.assertEqual(len(self.db.entries("%")),1)
        self.assertEqual(len(self.db.entries("' OR 1=1 --")),0)
        self.assertEqual(len(self.db.entries("WAGES")),1)

    def test_pagination(self):
        for i in range(8):
            self.db.save(example(f"Query number {i}"))
        self.assertEqual(len(self.db.entries(page=1)),3)

    def test_backup(self):
        i=self.db.save(example())
        target=self.db.backup(self.root/"backup.db")
        self.assertEqual(Archive(target).load(i)[0],example())
        with self.assertRaises(FileExistsError):
            self.db.backup(target)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            self.db.save({"question":"test"})

class QualityTests(unittest.TestCase):
    def test_fragments(self):
        for q in ("27 Does AI move wages and can we determine why?",
                  "H3: Manufacturing experiences higher job displacement.",
                  "but at the same time it creates high-skilled employment.",
                  "Hiring has slowed 25 5.2 What the evidence disputes 27 Does AI matter?",
                  "Jobs | Growth | 15%", "This is where the source was cut off"):
            self.assertFalse(passages([NS(source_id="S1",content=q)]),q)
        q="AI can improve quality inspection in factories."
        self.assertTrue(passages([NS(source_id="S1",content=q)]))

    def test_qualification(self):
        self.assertTrue(reason("AI reduces shortages.","AI can reduce shortages."))
        self.assertTrue(reason("Costs fell by 30%.","Costs fell by 10%."))

    def test_categories(self):
        for term,quote in [("workforce skills","Skills shortages hinder adoption."),
                           ("job creation","The study identifies AI creating jobs."),
                           ("job creation","The sector creates high-skilled employment."),
                           ("environmental impact","The lifecycle GHG emissions fell."),
                           ("productivity","Output per employee increased.")]:
            self.assertTrue(matches(term,quote),term)
        self.assertFalse(matches("productivity","Operations became cheaper."))

    def test_forecasts(self):
        self.assertFalse(is_forecast("AI supports demand forecasting and quality inspection."))
        self.assertTrue(is_forecast("Analysts forecast an increase in hiring."))

    def test_exclusion(self):
        x=example()
        x["verification"]["decisions"][0]["verdict"]="partially_supported"
        self.assertNotIn("Employee wages rose",WriterAgent().write(x))

    def test_missing_evidence(self):
        x=example()
        x["research"]["sources"][0]["content"]="Another sentence."
        self.assertNotIn("Employee wages rose",WriterAgent().write(x))

if __name__=="__main__":
    unittest.main(verbosity=2)
