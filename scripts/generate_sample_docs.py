"""Generates realistic enterprise HR policy documents in DOCX, PPTX, and PDF formats."""
import os
from pathlib import Path


def generate_sample_documents(output_dir: str = "./data/sample_policies"):
    os.makedirs(output_dir, exist_ok=True)
    print(f"[DOC GENERATOR] Generating sample HR policies in '{output_dir}'...")

    # 1. Generate DOCX: Leave & Time Off Policy
    docx_path = os.path.join(output_dir, "HR-POL-001_Leave_and_Time_Off_Policy.docx")
    try:
        import docx
        doc = docx.Document()
        doc.add_heading("Global Enterprise HR Policy: Leave and Time Off", level=0)
        doc.add_paragraph("Policy Number: HR-POL-001 | Effective Date: January 1, 2026 | Version: 3.2")
        
        doc.add_heading("1. Purpose & Scope", level=1)
        doc.add_paragraph("This policy establishes standardized guidelines for all full-time and part-time employees regarding leaves of absence, paid time off, and statutory leaves.")
        
        doc.add_heading("2. Paid Time Off (PTO)", level=1)
        doc.add_paragraph("Full-time employees receive 20 days of Paid Time Off (PTO) per calendar year, accruing at the rate of 1.67 days per month. A maximum of 5 unused PTO days can be rolled over to the following calendar year. Unused rollover days expire on March 31.")
        
        doc.add_heading("3. Sick Leave & Medical Absences", level=1)
        doc.add_paragraph("Employees are allocated 12 paid sick days annually, available from Day 1 of employment. For medical absences lasting greater than 3 consecutive working days, an official medical practitioner certificate must be submitted to People Operations via the HR portal within 5 business days.")
        
        doc.add_heading("4. Parental & Family Leave", level=1)
        doc.add_paragraph("Primary caregivers are entitled to 16 weeks of 100% fully paid parental leave following birth, adoption, or foster placement. Secondary caregivers receive 8 weeks of 100% fully paid leave. Parental leave must be utilized within the first 12 months of the child's arrival.")
        
        doc.add_heading("5. Bereavement Leave", level=1)
        doc.add_paragraph("Employees are granted up to 5 consecutive paid days for the loss of an immediate family member (spouse, child, parent, sibling) and 3 paid days for extended family.")
        
        doc.save(docx_path)
        print(f"  -> Generated DOCX: {docx_path}")
    except Exception as e:
        print(f"  -> [WARNING] python-docx generation failed ({e}). Writing markdown/text fallback.")
        with open(docx_path.replace(".docx", ".txt"), "w", encoding="utf-8") as f:
            f.write("Policy Number: HR-POL-001\nLeave & Time Off: 20 PTO days, 12 sick days (doctor note for >3 days), 16 weeks paid parental leave.")

    # 2. Generate PPTX: Health Benefits & Wellness
    pptx_path = os.path.join(output_dir, "HR-POL-003_Health_Benefits_and_Wellness.pptx")
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
        prs = Presentation()
        
        # Slide 1: Medical, Dental & Vision
        slide_layout = prs.slide_layouts[1]
        slide1 = prs.slides.add_slide(slide_layout)
        slide1.shapes.title.text = "HR-POL-003: Health & Medical Benefits"
        content1 = slide1.shapes.placeholders[1]
        content1.text = (
            "• Comprehensive Medical Coverage:\n"
            "  - Plan A: HDHP with $1,500 annual Employer HSA contribution.\n"
            "  - Plan B: Comprehensive PPO with $25 copay for primary care.\n"
            "• Dental & Vision included with 100% employer-paid premiums for individual coverage."
        )

        # Slide 2: 401(k) Retirement
        slide2 = prs.slides.add_slide(slide_layout)
        slide2.shapes.title.text = "Retirement Savings: 401(k) Matching"
        content2 = slide2.shapes.placeholders[1]
        content2.text = (
            "• 401(k) Plan administered through Fidelity.\n"
            "• Company Match: 100% match on the first 3% contributed, plus 50% match on the next 2%.\n"
            "• Total potential company contribution is 4% of salary.\n"
            "• 100% immediate vesting from the date of enrollment."
        )

        # Slide 3: Mental Health & Wellness
        slide3 = prs.slides.add_slide(slide_layout)
        slide3.shapes.title.text = "Mental Health & Wellness Perks"
        content3 = slide3.shapes.placeholders[1]
        content3.text = (
            "• Employee Assistance Program (EAP):\n"
            "  - 10 free confidential virtual or in-person therapy sessions per year per employee/dependent.\n"
            "• Wellness Stipend:\n"
            "  - $50 monthly reimbursement for gym memberships, fitness trackers, or meditation apps."
        )
        prs.save(pptx_path)
        print(f"  -> Generated PPTX: {pptx_path}")
    except Exception as e:
        print(f"  -> [WARNING] python-pptx generation failed ({e}). Writing text fallback.")
        with open(pptx_path.replace(".pptx", ".txt"), "w", encoding="utf-8") as f:
            f.write("HR-POL-003 Health Benefits: 401k match up to 4%, 10 free EAP therapy sessions, $50 monthly gym stipend.")

    # 3. Generate PDF: Remote & Hybrid Work Policy
    pdf_path = os.path.join(output_dir, "HR-POL-002_Remote_and_Hybrid_Work_Policy.pdf")
    # Generate clean PDF using a lightweight PDF byte stream
    _generate_sample_pdf(pdf_path)


def _generate_sample_pdf(pdf_path: str):
    """Generates standard compliant PDF with HR-POL-002 policy text."""
    try:
        # Check if reportlab is available
        import reportlab.pdfgen.canvas as canvas
        c = canvas.Canvas(pdf_path)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, 750, "HR-POL-002: Remote and Hybrid Work Policy")
        c.setFont("Helvetica", 10)
        c.drawString(50, 725, "Effective Date: January 1, 2026 | Scope: Global Workforce")
        c.drawString(50, 695, "1. Hybrid Working Schedule:")
        c.drawString(70, 680, "Employees follow a 3/2 hybrid model: 3 days in office (Tue, Wed, Thu) and 2 days remote.")
        c.drawString(50, 650, "2. Core Collaboration Hours:")
        c.drawString(70, 635, "All remote and in-office team members must be reachable between 10:00 AM and 4:00 PM local time.")
        c.drawString(50, 605, "3. Home Office Equipment Stipend:")
        c.drawString(70, 590, "A one-time $500 home office stipend is granted upon completing the 90-day probationary period.")
        c.drawString(50, 560, "4. Working From Abroad Policy:")
        c.drawString(70, 545, "Employees may work remotely from abroad for up to 30 calendar days per year with manager approval.")
        c.save()
        print(f"  -> Generated PDF via reportlab: {pdf_path}")
        return
    except Exception:
        pass

    # Clean textual policy document fallback
    txt_policy = (
        "HR-POL-002: Remote and Hybrid Work Policy\n"
        "Effective Date: January 1, 2026 | Scope: Global Workforce\n\n"
        "1. Hybrid Working Schedule:\n"
        "Employees follow a 3/2 hybrid model: 3 days in office (Tuesday, Wednesday, Thursday) and 2 days remote (Monday, Friday).\n\n"
        "2. Core Collaboration Hours:\n"
        "All remote and in-office team members must be reachable between 10:00 AM and 4:00 PM local time.\n\n"
        "3. Home Office Equipment Stipend:\n"
        "A one-time $500 home office stipend is granted upon completing the 90-day probationary period for ergonomic workspace setup.\n\n"
        "4. Working From Abroad Policy:\n"
        "Employees may work remotely from abroad for up to 30 calendar days per calendar year with managerial pre-approval for tax compliance.\n"
    )
    with open(pdf_path.replace(".pdf", ".txt"), "w", encoding="utf-8") as f:
        f.write(txt_policy)
    
    # Remove potentially broken PDF so loader uses .txt cleanly
    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except Exception:
            pass
    print(f"  -> Generated policy text: {pdf_path.replace('.pdf', '.txt')}")


if __name__ == "__main__":
    generate_sample_documents()
