from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


AspectRatio = Literal["9:16", "16:9", "1:1"]
QualityPreset = Literal["draft", "hd"]
MusicStyle = Literal[
    "ambient_pulse",
    "upbeat_tech",
    "lo_fi_chill",
    "cinematic_build",
    "clean_corporate",
    "dark_focus_beat",
    "warm_acoustic_pulse",
    "none",
]
StylePackId = Literal[
    "auto_brand",
    "neo_brutal",
    "dark_saas",
    "editorial",
    "paper_craft",
    "vox_editorial",
    "blueprint_tech",
]
VideoFormId = Literal[
    "screen_tour",
    "orbit_3d",
    "craft_collage",
    "bento_showcase",
    "kinetic_launch",
    "problem_solution",
    "screen_recording_reel",
    "comparison_ad",
    "dev_spotlight",
    "explainer_workflow",
    "explainer_timeline",
    "explainer_debate",
    "explainer_concept",
]
SceneKind = Literal[
    "brand_wipe",
    "kinetic_statement",
    "card_pop",
    "browser_sim",
    "typing_cta",
    "screenshot_scroll",
    "bento_grid",
    "video_clip",
    "feature_ticker",
    "split_compare",
    "logo_parade",
    "code_snippet",
    "showcase_3d",
    "ui_explode",
    "flow_diagram",
    "timeline_track",
    "chart_spotlight",
    "concept_map",
    "debate_split",
    "dot_matrix",
    "checklist_pop",
    "counter_ticker",
]
TransitionKind = Literal[
    "color_wipe",
    "wavy_curtain",
    "slide_left",
    "zoom_through",
    "morph_circle",
    "crossfade",
    "none",
]
BrowserSimMode = Literal["status_flip", "screenshot_walkthrough", "metric_counter"]
DeviceFrameKind = Literal["browser", "laptop", "phone"]


class FeatureItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=90)
    description: str = Field(default="", max_length=220)
    badge: str = Field(default="", max_length=16)


class HighlightClip(BaseModel):
    id: str = ""
    start_sec: float = Field(default=0.0, ge=0.0)
    end_sec: float = Field(default=3.0, ge=0.5)
    duration: float = Field(default=3.0, ge=1.5, le=8.0)
    focus_x: float = Field(default=0.5, ge=0.1, le=0.9)
    focus_y: float = Field(default=0.5, ge=0.1, le=0.9)
    label: str = "Feature"
    thumb_id: Optional[str] = None


class SceneInput(BaseModel):
    id: str = ""
    kind: SceneKind
    duration: float = Field(default=3.0, ge=1.5, le=12.0)
    transition: TransitionKind = "color_wipe"
    badge: str = ""
    headline: str = ""
    highlight: str = ""
    subtext: str = ""
    stamp: str = ""
    items: list[dict[str, Any]] = Field(default_factory=list)
    sim_mode: BrowserSimMode = "screenshot_walkthrough"
    device_frame: DeviceFrameKind = "browser"
    browser_url: str = ""
    typing_placeholder: str = "you@example.com"
    typing_text: str = "hello@example.com"
    button_label: str = "TRY NOW"
    success_text: str = "Done!"
    image_id: Optional[str] = None
    image_ids: list[str] = Field(default_factory=list)
    hotspot_x: float = Field(default=0.55, ge=0.1, le=0.9)
    hotspot_y: float = Field(default=0.45, ge=0.1, le=0.9)
    regions: list[dict[str, Any]] = Field(default_factory=list)
    video_id: Optional[str] = None
    clip_start: float = 0.0
    clip_end: float = 3.0
    narration: str = ""


class PromoRequest(BaseModel):
    template: str = "product_promo"
    video_form: VideoFormId = "screen_tour"
    style_pack: StylePackId = "auto_brand"
    variation: int = 0
    site_category: str = ""
    topic_text: str = ""
    topic_domain: str = ""
    explainer_length: str = "standard"
    brain_mode: str = "auto"
    llm_model: Optional[str] = None
    explainer_data: Optional[dict[str, Any]] = None
    captions_enabled: bool = True
    product_name: str = Field(..., min_length=1, max_length=80)
    tagline: str = Field(default="", max_length=180)
    problem_hook: str = Field(default="", max_length=160)
    highlight_phrase: str = Field(default="", max_length=40)
    features: list[FeatureItem] = Field(default_factory=list, max_length=6)
    cta_text: str = Field(default="Try it free today", max_length=60)
    cta_url: str = Field(default="", max_length=120)
    aspect_ratio: AspectRatio = "16:9"
    quality: QualityPreset = "draft"
    accent_color: Optional[str] = None
    logo_id: Optional[str] = None
    image_ids: list[str] = Field(default_factory=list)
    recording_id: Optional[str] = None
    highlight_clips: list[HighlightClip] = Field(default_factory=list)
    scenes: Optional[list[SceneInput]] = None
    voice_enabled: bool = False
    voice_rate: int = Field(default=1, ge=-5, le=5)
    voice_name: Optional[str] = None
    music_enabled: bool = True
    music_style: MusicStyle = "upbeat_tech"
    beat_sync: bool = True
    sfx_enabled: bool = True
    custom_music_id: Optional[str] = None
    custom_bpm: Optional[float] = None
    custom_beats: list[float] = Field(default_factory=list)
    fps: int = Field(default=30, ge=24, le=60)


class ScrapeRequest(BaseModel):
    url: str


class RawTextRequest(BaseModel):
    text: str


class ExplainerRequest(BaseModel):
    text: str
    domain_hint: str = "auto"
    length_preset: str = "standard"
    brain_mode: str = "auto"
    llm_model: Optional[str] = None


class OllamaPullRequest(BaseModel):
    model: str = "qwen2.5:1.5b"


class AnalyzeRecordingRequest(BaseModel):
    video_id: str
    max_clips: int = Field(default=4, ge=1, le=8)


class SocialMusicRequest(BaseModel):
    topic: str = ""
    domain: str = "general_topic"
    bpm: float = 118.0
    aspect_ratio: AspectRatio = "16:9"


class PlanVideoRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    tagline: str = ""
    raw_text: str = ""
    cta_url: str = ""
    cta_text: str = "Try it today"
    features: list[dict[str, Any]] = Field(default_factory=list)
    sections: list[dict[str, Any]] = Field(default_factory=list)
    stats_hint: list[dict[str, Any]] = Field(default_factory=list)
    quotes_hint: list[str] = Field(default_factory=list)
    code_hint: list[str] = Field(default_factory=list)
    image_ids: list[str] = Field(default_factory=list)
    image_catalog: list[dict[str, Any]] = Field(default_factory=list)
    dossier: Optional[dict[str, Any]] = None
    mode: str = "product"
    variation: int = 0
    brain_mode: str = "zero_llm"
    llm_model: Optional[str] = None
    aspect_ratio: AspectRatio = "16:9"


class SfxEvent(BaseModel):
    time: float
    kind: Literal[
        "pop",
        "click",
        "key",
        "whoosh",
        "chime",
        "slide_in",
        "notification",
        "sparkle",
        "bass_drop",
        "snap",
        "ding",
    ]


class SceneSpec(BaseModel):
    id: str
    kind: SceneKind
    duration: float
    start_time: float
    transition: TransitionKind = "color_wipe"
    badge: str = ""
    headline: str = ""
    highlight: str = ""
    subtext: str = ""
    stamp: str = ""
    items: list[dict[str, Any]] = Field(default_factory=list)
    sim_mode: BrowserSimMode = "screenshot_walkthrough"
    device_frame: DeviceFrameKind = "browser"
    browser_url: str = ""
    typing_placeholder: str = "you@example.com"
    typing_text: str = "hello@example.com"
    button_label: str = "TRY NOW"
    success_text: str = "Done!"
    image_id: Optional[str] = None
    image_ids: list[str] = Field(default_factory=list)
    hotspot_x: float = 0.55
    hotspot_y: float = 0.45
    regions: list[dict[str, Any]] = Field(default_factory=list)
    video_id: Optional[str] = None
    clip_start: float = 0.0
    clip_end: float = 3.0
    narration: str = ""
    audio_path: Optional[str] = None
    is_outro: bool = False


class Storyboard(BaseModel):
    id: str
    template: str
    video_form: VideoFormId
    style_pack: StylePackId
    width: int
    height: int
    fps: int
    total_duration: float
    bpm: float = 124.0
    beat_grid: list[float] = Field(default_factory=list)
    theme: dict[str, Any]
    scenes: list[SceneSpec]
    sfx_events: list[SfxEvent] = Field(default_factory=list)
    logo_id: Optional[str] = None
    cta_url: str = ""
    product_name: str = ""
    captions_enabled: bool = False
