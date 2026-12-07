"""Repeatable source PDFs, including deliberately misleading evidence."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from app.config import CORPUS_DIR


CORPUS = [
    dict(id='doc_manual', filename='01_equipment_operations_manual.pdf', title='Equipment Operations Manual', doc_type='manual', version='2.0', effective_date='2026-02-01', pages=[[
        ('1.1 / Legacy model exemption', 'Air Compressor CP-X100 may operate in 60-minute warm-start increments.'),
        ('1.2 / Extrusion air supply', 'Air Compressor CP-X200 MUST remain continuously energized whenever Extruder A EX-200 is operating.'),
        ('1.3 / Packaging air supply', 'Air Compressor CP-X200 MUST remain continuously energized whenever Packaging Line B PK-450 is operating.'),
    ], [
        ('2.1 / Cooling loop', 'Water Pump WP-120 must operate whenever Thermal Curing C TC-900 is active to maintain cooling loop pressure.'),
        ('2.2 / Operator guidance', 'Avoid running heavy equipment during dusty afternoon winds when possible.'),
    ]]),
    dict(id='doc_sop_v1_1', filename='02_sop_04_line_sequencing_v1_1.pdf', title='SOP-04 Line Sequencing', doc_type='sop', version='1.1', effective_date='2025-06-15', pages=[[
        ('Section 2 / Warm-start procedure', 'Extruder A EX-200 may operate in 60-minute warm-start increments.'),
        ('Section 3 / Batch handoff', 'Packaging Line B PK-450 must NOT start until Extruder A EX-200 has completed all required batches.'),
    ]]),
    dict(id='doc_ecn', filename='03_ecn_2026_03_thermal_update.pdf', title='ECN-2026-03 Thermal Update', doc_type='ecn', version='3.0', effective_date='2026-03-10', supersedes_doc_id='doc_sop_v1_1', pages=[[
        ('Section 2 / Effective immediately', 'EFFECTIVE IMMEDIATELY (supersedes SOP-04 v1.1 Section 2): After startup, Extruder A EX-200 must operate continuously for at least 180 minutes without interruption.'),
        ('Safety bulletin / Cooldown requirement', 'Industrial Chiller CH-500 must operate during all active hours of Thermal Curing C TC-900 PLUS 1 hour (60 minutes) of post-curing cooldown. SAFETY CRITICAL.'),
    ]]),
    dict(id='doc_mwo', filename='04_maintenance_mwo_408_and_shift_memo.pdf', title='MWO-408 & Shift Memorandum', doc_type='maintenance', version='1.0', effective_date='2026-12-01', pages=[[
        ('Work order / Mandatory isolation', 'Maintenance Work Order #MWO-408: Thermal Curing C TC-900 is LOCKED OUT for bearing calibration from 11:00 to 13:00.'),
    ], [
        ('Informal memorandum / Supervisor request', 'Shift Supervisor Informal Memo: Try to schedule Thermal Curing C TC-900 during 11:00 to 13:00 to clear midday backlog.'),
    ]]),
]


def generate_corpus(directory=CORPUS_DIR):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for doc in CORPUS:
        pdf = canvas.Canvas(str(directory/doc['filename']), pagesize=(595, 842), invariant=1)
        pdf.setTitle(doc['title'])
        pdf.setAuthor('GRAO Demo Plant / Engineering Office')
        for number, sections in enumerate(doc['pages'], 1):
            pdf.setFillColor(HexColor('#101319'))
            pdf.rect(0, 754, 595, 88, fill=1, stroke=0)
            pdf.setFillColor(HexColor('#38BDF8'))
            pdf.setFont('Helvetica-Bold', 10)
            pdf.drawString(44, 812, 'GRAO / LINE-01 / CONTROLLED ENGINEERING COPY')
            pdf.setFillColor(HexColor('#FFFFFF'))
            pdf.setFont('Helvetica-Bold', 19)
            pdf.drawString(44, 780, doc['title'])
            pdf.setFillColor(HexColor('#5C6573'))
            pdf.setFont('Helvetica', 10)
            pdf.drawString(44, 728, f"VERSION {doc['version']}    |    EFFECTIVE {doc['effective_date']}    |    {doc['doc_type'].upper()}")
            y = 674
            for heading, paragraph in sections:
                pdf.setFillColor(HexColor('#101319'))
                pdf.setFont('Helvetica-Bold', 11)
                pdf.drawString(44, y, heading)
                y -= 30
                pdf.setFont('Helvetica', 12)
                for line in simpleSplit(paragraph, 'Helvetica', 12, 500):
                    pdf.drawString(44, y, line)
                    y -= 19
                y -= 42
            pdf.setStrokeColor(HexColor('#CBD5E1'))
            pdf.line(44, 62, 551, 62)
            pdf.setFillColor(HexColor('#5C6573'))
            pdf.setFont('Helvetica', 9)
            pdf.drawString(44, 43, 'SYNTHETIC HACKATHON CORPUS / NOT AN OPERATING INSTRUCTION')
            pdf.drawRightString(551, 43, f'{number} / {len(doc["pages"])}')
            pdf.showPage()
        pdf.save()
    return directory


if __name__ == '__main__':
    print(generate_corpus())
