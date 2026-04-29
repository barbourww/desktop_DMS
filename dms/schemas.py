from __future__ import annotations
from typing import Any, Dict, List, Literal
from pydantic import BaseModel, Field, validator


class MessageTextRequest(BaseModel):
    text: str = Field(..., max_length=500)
    layout: Literal["compact", "large"] = Field(
        "compact",
        description="Render mode: 'compact' wraps to multiple lines, 'large' renders a single larger line.",
        example="large",
    )

    @validator("text")
    def strip_text(cls, value: str) -> str:
        return value.strip()


class MessageFormatRequest(BaseModel):
    html: str = Field(..., max_length=2000)
    layout: Literal["compact", "large"] = Field(
        "compact",
        description="Render mode: 'compact' wraps to multiple lines, 'large' renders a single larger line.",
        example="large",
    )

    scroll: bool | None = Field(False, description="Reserved for future scrolling behavior")

    @validator("html")
    def strip_html(cls, value: str) -> str:
        return value.strip()


class MessageTextResponse(BaseModel):
    text: str


class MessageFormatResponse(BaseModel):
    html: str


class ImageResponse(BaseModel):
    image: List[List[List[int]]]

    @validator("image")
    def validate_image(cls, value: List[List[List[int]]]):
        for row in value:
            for pixel in row:
                if len(pixel) != 3 or any(not (0 <= c <= 255) for c in pixel):
                    raise ValueError("Pixels must be RGB values 0-255")
        return value


class ErrorResponse(BaseModel):
    detail: str


class DMSMetadataResponse(BaseModel):
    asset_id: str
    device_type: str
    manufacturer: str
    model: str
    location_description: str
    ifc_mapping: Dict[str, Any]
    capabilities: Dict[str, Any]


class DMSStatusResponse(BaseModel):
    online: bool
    current_text: str
    current_html: str
    current_layout: str
    matrix: Dict[str, Any]
    render: Dict[str, Any]
    ifc_mapping: Dict[str, Any]


class RRFBMetadataResponse(BaseModel):
    asset_id: str
    device_type: str
    manufacturer: str
    model: str
    location_description: str
    controller_endpoint: str
    ifc_mapping: Dict[str, Any]
    capabilities: Dict[str, Any]


class RRFBStatusDetailResponse(BaseModel):
    online: bool
    relay_status: int
    relay_state_text: str
    controller_endpoint: str
    raw_status: Dict[str, Any]
    ifc_mapping: Dict[str, Any]


class IFCExchangeResponse(BaseModel):
    schema_name: str
    schema_version: str
    exchange_type: str
    entity_type: str
    global_id: str
    name: str
    description: str
    object_type: str
    identification: Dict[str, Any]
    placement: Dict[str, Any]
    property_sets: Dict[str, Dict[str, Any]]
    operational_status: Dict[str, Any]
