from fastapi import APIRouter
from fastapi.responses import Response

from app.schemas.phase1 import ReportRequest
from app.services.report.pdf_service import generate_crop_report_pdf

router = APIRouter(tags=["Report"])


@router.post("/report")
async def create_report(request: ReportRequest) -> Response:
    """Generate and return a downloadable crop advisory PDF report."""
    pdf_bytes = generate_crop_report_pdf(request)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="krishimitra_report.pdf"',
        },
    )
