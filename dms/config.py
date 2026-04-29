from pydantic import BaseSettings, Field, validator


class Settings(BaseSettings):
    matrix_width: int = Field(64, env="DMS_MATRIX_WIDTH")
    matrix_height: int = Field(32, env="DMS_MATRIX_HEIGHT")
    brightness: int = Field(50, env="DMS_BRIGHTNESS")
    default_font_size: int = Field(12, env="DMS_FONT_SIZE")
    large_font_size: int = Field(20, env="DMS_LARGE_FONT_SIZE")
    default_color: str = Field("#FFFFFF", env="DMS_DEFAULT_COLOR")
    background_color: str = Field("#000000", env="DMS_BACKGROUND_COLOR")
    font_path: str | None = Field(None, env="DMS_FONT_PATH")
    basic_user: str = Field("admin", env="DMS_BASIC_USER")
    basic_pass: str = Field("changeme", env="DMS_BASIC_PASS")
    allow_default_creds: bool = Field(True, env="DMS_ALLOW_DEFAULT_CREDS")
    rrfb_status_url: str = Field("http://192.168.1.46/api/slot/0/io/relay/0/relayStatus", env="DMS_RRFB_STATUS_URL")
    rrfb_accept_header: str = Field("application/json;version=vdn.dac.v1", env="DMS_RRFB_ACCEPT")

    class Config:
        env_file = ".env"

    @validator("brightness")
    def clamp_brightness(cls, value: int) -> int:
        return max(1, min(100, value))

    @validator("default_font_size", "large_font_size")
    def clamp_font_size(cls, value: int) -> int:
        return max(6, min(64, value))

    @validator("default_color", "background_color")
    def normalize_color(cls, value: str) -> str:
        if not value.startswith("#") or len(value) not in {7, 4}:
            raise ValueError("Colors must be hex like #RRGGBB or #RGB")
        return value.lower()

    @validator("basic_user", "basic_pass")
    def require_auth(cls, value: str, field):
        if not value:
            raise ValueError(f"{field.name} must not be empty")
        return value

    def validate_security(self) -> None:
        if not self.allow_default_creds and (self.basic_user == "admin" and self.basic_pass == "changeme"):
            raise ValueError("Default credentials are disallowed; set DMS_BASIC_USER/DMS_BASIC_PASS")


settings = Settings()
settings.validate_security()
