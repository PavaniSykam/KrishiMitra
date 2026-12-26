import logging

from fastapi import APIRouter, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response

from app.schemas.phase1 import ReportRequest

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Report"])


def _build_pdf(request: ReportRequest) -> bytes:
    """Generate PDF report bytes lazily in a worker thread."""
    from app.services.report.pdf_service import generate_crop_report_pdf

    return generate_crop_report_pdf(request)


@router.post("/report")
async def create_report(request: ReportRequest) -> Response:
    """Generate and return a downloadable crop advisory PDF report."""
    try:
        pdf_bytes = await run_in_threadpool(_build_pdf, request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("PDF report generation failed for crop '%s': %s", request.crop, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate PDF report.",
        ) from exc

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="krishimitra_report.pdf"',
        },
    )
