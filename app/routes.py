from __future__ import annotations
from fastapi import APIRouter, Body, Depends, Security, HTTPException, status, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import secrets
from html import escape
from typing import Any

from dms import schemas
from dms.config import settings
from dms.message_store import MessageStore
from dms.rrfb import RRFBClient

router = APIRouter()
security = HTTPBasic()


def _dms_ifc_reference() -> dict[str, Any]:
    return {
        "facility_type": "RoadsideEquipment",
        "facility_id": "IFC-DMS-001",
        "corridor_id": "COR-I95-NB",
        "intersection_id": "INT-042",
        "roadway_name": "Main St at 3rd Ave",
        "linear_reference_ft": 128.4,
        "gps": {"latitude": 40.71281, "longitude": -74.00591},
        "mounting": {"support_type": "pedestal", "height_ft": 8.0, "facing": "northbound"},
    }


def _rrfb_ifc_reference() -> dict[str, Any]:
    return {
        "facility_type": "PedestrianCrossingDevice",
        "facility_id": "IFC-RRFB-001",
        "crossing_id": "XWALK-042",
        "intersection_id": "INT-042",
        "roadway_name": "Main St at 3rd Ave",
        "approach": "eastbound",
        "gps": {"latitude": 40.71284, "longitude": -74.00588},
        "mounting": {"support_type": "pole", "height_ft": 11.5, "facing": "crosswalk"},
    }


def _dms_ifc_exchange(store: MessageStore | None = None) -> schemas.IFCExchangeResponse:
    current_text = store.get_text() if store else ""
    current_layout = store.get_layout() if store else "compact"
    return schemas.IFCExchangeResponse(
        schema_name="IFC-inspired roadside asset exchange",
        schema_version="1.0",
        exchange_type="metadata" if store is None else "status",
        entity_type="IfcSign",
        global_id="2Rk9eS7b54KQfDMS000001",
        name="Crosswalk Dynamic Message Sign",
        description="Pedestrian crossing message sign driven by Raspberry Pi and RGB matrix bonnet.",
        object_type="DynamicMessageSign",
        identification={
            "asset_id": "dms-001",
            "facility_id": "IFC-DMS-001",
            "corridor_id": "COR-I95-NB",
        },
        placement={
            "site_name": "Main St and 3rd Ave",
            "latitude": 40.71281,
            "longitude": -74.00591,
            "linear_reference_ft": 128.4,
            "mounting": {"support_type": "pedestal", "height_ft": 8.0, "facing": "northbound"},
        },
        property_sets={
            "Pset_ManufacturerTypeInformation": {
                "Manufacturer": "Adafruit + Raspberry Pi integration",
                "ModelReference": "RGB Matrix Bonnet 64x32",
            },
            "Pset_RoadsideSignCommon": {
                "DisplayWidthPx": settings.matrix_width,
                "DisplayHeightPx": settings.matrix_height,
                "SupportsHtmlFormatting": True,
                "SupportsSenseHatPlaceholders": True,
            },
        },
        operational_status={
            "Online": True,
            "CurrentText": current_text,
            "CurrentLayout": current_layout,
            "Brightness": settings.brightness,
        },
    )


def _rrfb_ifc_exchange(relay_status: int | None = None, raw_status: dict[str, Any] | None = None) -> schemas.IFCExchangeResponse:
    state_text = "unknown" if relay_status is None else ("on" if relay_status else "off")
    return schemas.IFCExchangeResponse(
        schema_name="IFC-inspired roadside asset exchange",
        schema_version="1.0",
        exchange_type="metadata" if relay_status is None else "status",
        entity_type="IfcSignal",
        global_id="0Lm2Df8c91PQRRFB00001",
        name="Crosswalk RRFB Controller",
        description="Rapid rectangular flashing beacon controlled through an HTTP relay endpoint.",
        object_type="RapidRectangularFlashingBeacon",
        identification={
            "asset_id": "rrfb-001",
            "facility_id": "IFC-RRFB-001",
            "crossing_id": "XWALK-042",
        },
        placement={
            "site_name": "Main St and 3rd Ave",
            "latitude": 40.71284,
            "longitude": -74.00588,
            "approach": "eastbound",
            "mounting": {"support_type": "pole", "height_ft": 11.5, "facing": "crosswalk"},
        },
        property_sets={
            "Pset_ManufacturerTypeInformation": {
                "Manufacturer": "Traffic Controller Integration",
                "ModelReference": "Relay-backed RRFB controller",
            },
            "Pset_RoadsideSignalCommon": {
                "ControllerEndpoint": settings.rrfb_status_url,
                "FlashPattern": "alternating beacon pair",
                "SupportsRemoteToggle": True,
            },
        },
        operational_status={
            "Online": relay_status is not None,
            "RelayStatus": relay_status,
            "RelayStateText": state_text,
            "RawStatus": raw_status or {},
        },
    )


def get_dependencies(request: Request):
    return (
        request.app.state.message_store,
        request.app.state.renderer,
        request.app.state.placeholder_provider,
        request.app.state.driver,
        request.app.state.rrfb_client,
    )


def authenticate(credentials: HTTPBasicCredentials = Security(security)) -> str:
    correct_user = secrets.compare_digest(credentials.username, settings.basic_user)
    correct_pass = secrets.compare_digest(credentials.password, settings.basic_pass)
    if not (correct_user and correct_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


@router.get("/message/text", response_model=schemas.MessageTextResponse)
async def get_message_text(
    _: str = Depends(authenticate),
    request: Request = None,
):
    store: MessageStore = request.app.state.message_store
    return schemas.MessageTextResponse(text=store.get_text())


@router.get("/message/format", response_model=schemas.MessageFormatResponse)
async def get_message_format(
    _: str = Depends(authenticate), request: Request = None
):
    store: MessageStore = request.app.state.message_store
    return schemas.MessageFormatResponse(html=store.get_html())


@router.get("/image", response_model=schemas.ImageResponse)
async def get_image(_: str = Depends(authenticate), request: Request = None):
    store: MessageStore = request.app.state.message_store
    return schemas.ImageResponse(image=store.get_image())


@router.get("/dms/metadata", response_model=schemas.DMSMetadataResponse)
async def get_dms_metadata(_: str = Depends(authenticate)):
    return schemas.DMSMetadataResponse(
        asset_id="dms-001",
        device_type="dynamic_message_sign",
        manufacturer="Adafruit + Raspberry Pi integration",
        model="RGB Matrix Bonnet 64x32",
        location_description="Pedestrian crossing cabinet at Main St and 3rd Ave",
        ifc_mapping=_dms_ifc_reference(),
        capabilities={
            "supports_plain_text": True,
            "supports_formatted_html": True,
            "supports_rgb_matrix_image_readback": True,
            "layouts": ["compact", "large"],
            "sense_hat_placeholders": [
                "temp_c",
                "temp_f",
                "humidity_pct",
                "pressure_hpa",
                "pitch_deg",
                "roll_deg",
                "yaw_deg",
            ],
        },
    )


@router.get("/dms/status", response_model=schemas.DMSStatusResponse)
async def get_dms_status(_: str = Depends(authenticate), request: Request = None):
    store: MessageStore = request.app.state.message_store
    image = store.get_image()
    active_pixels = sum(1 for row in image for pixel in row if any(channel > 0 for channel in pixel))
    return schemas.DMSStatusResponse(
        online=True,
        current_text=store.get_text(),
        current_html=store.get_html(),
        current_layout=store.get_layout(),
        matrix={
            "width": settings.matrix_width,
            "height": settings.matrix_height,
            "brightness": settings.brightness,
            "default_font_size": settings.default_font_size,
            "large_font_size": settings.large_font_size,
        },
        render={
            "frame_has_content": active_pixels > 0,
            "active_pixels": active_pixels,
            "background_color": settings.background_color,
            "default_color": settings.default_color,
        },
        ifc_mapping=_dms_ifc_reference(),
    )


@router.get("/dms/metadata/ifc", response_model=schemas.IFCExchangeResponse)
async def get_dms_metadata_ifc(_: str = Depends(authenticate)):
    return _dms_ifc_exchange()


@router.get("/dms/status/ifc", response_model=schemas.IFCExchangeResponse)
async def get_dms_status_ifc(_: str = Depends(authenticate), request: Request = None):
    store: MessageStore = request.app.state.message_store
    return _dms_ifc_exchange(store)


# RRFB endpoints
@router.get("/rrfb/status")
async def rrfb_status(_: str = Depends(authenticate), request: Request = None):
    _, _, _, _, rrfb_client = get_dependencies(request)
    try:
        state = rrfb_client.get_status()
        return {"relayStatus": int(state)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RRFB status failed: {exc}")


@router.get("/rrfb/metadata", response_model=schemas.RRFBMetadataResponse)
async def get_rrfb_metadata(_: str = Depends(authenticate)):
    return schemas.RRFBMetadataResponse(
        asset_id="rrfb-001",
        device_type="rapid_rectangular_flashing_beacon",
        manufacturer="Traffic Controller Integration",
        model="Relay-backed RRFB controller",
        location_description="Crosswalk beacon cabinet at Main St and 3rd Ave",
        controller_endpoint=settings.rrfb_status_url,
        ifc_mapping=_rrfb_ifc_reference(),
        capabilities={
            "supports_status_read": True,
            "supports_on_off_toggle": True,
            "controller_protocol": "HTTP JSON relay bridge",
            "flash_pattern": "alternating beacon pair",
        },
    )


@router.get("/rrfb/status/detail", response_model=schemas.RRFBStatusDetailResponse)
async def get_rrfb_status_detail(_: str = Depends(authenticate), request: Request = None):
    _, _, _, _, rrfb_client = get_dependencies(request)
    try:
        status_detail = rrfb_client.get_status_detail()
        relay_status = int(status_detail["relay_status"])
        return schemas.RRFBStatusDetailResponse(
            online=True,
            relay_status=relay_status,
            relay_state_text="on" if relay_status else "off",
            controller_endpoint=settings.rrfb_status_url,
            raw_status=status_detail["raw_status"],
            ifc_mapping=_rrfb_ifc_reference(),
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RRFB detailed status failed: {exc}")


@router.get("/rrfb/metadata/ifc", response_model=schemas.IFCExchangeResponse)
async def get_rrfb_metadata_ifc(_: str = Depends(authenticate)):
    return _rrfb_ifc_exchange()


@router.get("/rrfb/status/ifc", response_model=schemas.IFCExchangeResponse)
async def get_rrfb_status_ifc(_: str = Depends(authenticate), request: Request = None):
    _, _, _, _, rrfb_client = get_dependencies(request)
    try:
        status_detail = rrfb_client.get_status_detail()
        relay_status = int(status_detail["relay_status"])
        return _rrfb_ifc_exchange(relay_status=relay_status, raw_status=status_detail["raw_status"])
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RRFB IFC status failed: {exc}")


@router.post("/rrfb/on")
async def rrfb_on(_: str = Depends(authenticate), request: Request = None):
    _, _, _, _, rrfb_client = get_dependencies(request)
    try:
        state = rrfb_client.set_status(True)
        return {"relayStatus": int(state)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RRFB on failed: {exc}")


@router.post("/rrfb/off")
async def rrfb_off(_: str = Depends(authenticate), request: Request = None):
    _, _, _, _, rrfb_client = get_dependencies(request)
    try:
        state = rrfb_client.set_status(False)
        return {"relayStatus": int(state)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RRFB off failed: {exc}")


@router.post("/rrfb/toggle")
async def rrfb_toggle(_: str = Depends(authenticate), request: Request = None):
    _, _, _, _, rrfb_client = get_dependencies(request)
    try:
        state = rrfb_client.toggle()
        return {"relayStatus": int(state)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RRFB toggle failed: {exc}")


@router.post(
    "/message/text",
    response_model=schemas.MessageTextResponse,
    responses={400: {"model": schemas.ErrorResponse}},
)
async def set_message_text(
    payload: schemas.MessageTextRequest = Body(
        ...,
        examples={
            "compact": {
                "summary": "Default compact layout",
                "value": {"text": "Crosswalk active", "layout": "compact"},
            },
            "large": {
                "summary": "Single large line",
                "value": {"text": "WALK", "layout": "large"},
            },
        },
    ),
    _: str = Depends(authenticate),
    request: Request = None,
):
    store, renderer, placeholder_provider, driver, _ = get_dependencies(request)
    resolved = placeholder_provider.apply(payload.text)
    sanitized_html = escape(resolved)
    result = renderer.render(html=sanitized_html, plain_text=resolved, layout=payload.layout)
    store.update(text=result.resolved_text, html=sanitized_html, image=result.image_matrix, layout=payload.layout)
    driver.display(result.image_matrix)
    return schemas.MessageTextResponse(text=result.resolved_text)


@router.post(
    "/message/format",
    response_model=schemas.MessageFormatResponse,
    responses={400: {"model": schemas.ErrorResponse}},
)
async def set_message_format(
    payload: schemas.MessageFormatRequest = Body(
        ...,
        examples={
            "compact": {
                "summary": "Compact formatted layout",
                "value": {
                    "html": "<span style='color:#00ff00'>WAIT</span><br><b>{temp_c}</b>",
                    "layout": "compact",
                },
            },
            "large": {
                "summary": "Single large formatted line",
                "value": {
                    "html": "<span style='color:#ffff00'><b>WALK</b></span>",
                    "layout": "large",
                },
            },
        },
    ),
    _: str = Depends(authenticate),
    request: Request = None,
):
    store, renderer, placeholder_provider, driver, _ = get_dependencies(request)
    resolved_html = placeholder_provider.apply(payload.html)
    result = renderer.render(html=resolved_html, plain_text=resolved_html, layout=payload.layout)
    store.update(text=result.resolved_text, html=result.sanitized_html, image=result.image_matrix, layout=payload.layout)
    driver.display(result.image_matrix)
    return schemas.MessageFormatResponse(html=result.sanitized_html)
