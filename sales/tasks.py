import os
import logging
from celery import shared_task
from django.conf import settings
from django.template.loader import render_to_string
from django.core.files.base import ContentFile
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors
from datetime import datetime

from .models import Sale

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=10)
def generate_invoice_pdf(self, sale_id):
    """
    Generate invoice PDF for a sale using ReportLab (Windows-friendly).
    Saves PDF to Sale.invoice_file and returns the file URL.
    """
    try:
        sale = Sale.objects.select_related("customer", "created_by").get(pk=sale_id)
    except Sale.DoesNotExist:
        logger.error("Sale %s not found for invoice generation", sale_id)
        return None

    # Prepare file paths
    filename = f"invoice_{sale.invoice_number}.pdf"
    file_path = os.path.join(settings.MEDIA_ROOT, "invoices", filename)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    try:
        # Create PDF document
        doc = SimpleDocTemplate(
            file_path,
            pagesize=letter,
            rightMargin=0.5 * inch,
            leftMargin=0.5 * inch,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
        )
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#333333'),
            spaceAfter=6,
            alignment=1,  # center
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#666666'),
            spaceAfter=12,
        )

        # Title
        story.append(Paragraph(getattr(settings, "COMPANY_NAME", "NewGenFLOW"), title_style))
        story.append(Paragraph("INVOICE", heading_style))
        story.append(Spacer(1, 0.3 * inch))

        # Invoice header info
        header_data = [
            ["Invoice #:", sale.invoice_number, "Date:", sale.created_at.strftime("%m/%d/%Y")],
            ["Customer:", sale.customer.name, "Email:", sale.customer.email or "N/A"],
            ["Created By:", sale.created_by.get_full_name() or sale.created_by.username, "", ""],
        ]
        header_table = Table(header_data, colWidths=[1.5 * inch, 2 * inch, 1.5 * inch, 2 * inch])
        header_table.setStyle(TableStyle([
            ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
            ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 0.3 * inch))

        # Items table
        items = sale.items.select_related("product").all()
        if items.exists():
            table_data = [["Product", "Qty", "Unit Price", "Line Total"]]
            for item in items:
                table_data.append([
                    item.product.name,
                    str(item.quantity),
                    f"₹{item.line_total / item.quantity:.2f}",
                    f"₹{item.line_total:.2f}",
                ])
            
            # Add totals row
            table_data.append(["", "", "Grand Total:", f"₹{sale.grand_total:.2f}"])

            items_table = Table(table_data, colWidths=[3 * inch, 0.75 * inch, 1 * inch, 1.25 * inch])
            items_table.setStyle(TableStyle([
                ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 11),
                ('FONT', (0, 1), (-1, -2), 'Helvetica', 10),
                ('FONT', (2, -1), (-1, -1), 'Helvetica-Bold', 11),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#333333')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('GRID', (0, 0), (-1, -2), 1, colors.black),
                ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f0f0f0')),
                ('GRID', (0, -1), (-1, -1), 1, colors.black),
                ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f9f9f9')]),
            ]))
            story.append(items_table)

        story.append(Spacer(1, 0.5 * inch))
        story.append(Paragraph("Thank you for your business!", styles['Normal']))

        # Build PDF
        doc.build(story)
        
        # Save to model FileField
        with open(file_path, "rb") as f:
            sale.invoice_file.save(filename, ContentFile(f.read()), save=True)
        
        logger.info("Invoice PDF generated for sale %s: %s", sale_id, filename)
        return sale.invoice_file.url

    except Exception as exc:
        logger.error("Failed to generate PDF for sale %s: %s", sale_id, exc)
        # Fallback: write a text summary
        fallback_filename = f"invoice_{sale.invoice_number}.txt"
        fallback_path = os.path.join(settings.MEDIA_ROOT, "invoices", fallback_filename)
        with open(fallback_path, "w", encoding="utf-8") as fh:
            fh.write("=" * 60 + "\n")
            fh.write(f"{getattr(settings, 'COMPANY_NAME', 'NewGenFLOW').center(60)}\n")
            fh.write("INVOICE\n")
            fh.write("=" * 60 + "\n\n")
            fh.write(f"Invoice Number: {sale.invoice_number}\n")
            fh.write(f"Date: {sale.created_at.strftime('%m/%d/%Y')}\n")
            fh.write(f"Customer: {sale.customer.name}\n")
            fh.write(f"Email: {sale.customer.email or 'N/A'}\n")
            fh.write(f"Created By: {sale.created_by.get_full_name() or sale.created_by.username}\n\n")
            fh.write("-" * 60 + "\n")
            fh.write("ITEMS\n")
            fh.write("-" * 60 + "\n")
            for item in sale.items.select_related("product").all():
                fh.write(f"{item.product.name:40s} x{item.quantity:3d} = ₹{item.line_total:8.2f}\n")
            fh.write("-" * 60 + "\n")
            fh.write(f"{'GRAND TOTAL':40s}        ₹{sale.grand_total:8.2f}\n")
            fh.write("=" * 60 + "\n")
        
        with open(fallback_path, "rb") as f:
            sale.invoice_file.save(fallback_filename, ContentFile(f.read()), save=True)
        logger.warning("PDF generation failed, fallback TXT created for sale %s", sale_id)
        return sale.invoice_file.url

