from __future__ import annotations

import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch

from PIL import Image, ImageDraw

from app.extractor import scrape_product_url
from app.main import UPLOADS_DIR, api_plan_video
from app.models import PlanVideoRequest, PromoRequest
from app.nlp_analyzer import analyze_content_dossier
from app.planner import build_storyboard
from app.video_director import _RECENT_ARC_MEMORY, create_video_plan


ROOT = Path(__file__).resolve().parent.parent


RICH_DEV_HTML = """
<!doctype html>
<html>
<head>
  <title>TraceKit — Instant API Observability for Engineers</title>
  <meta name="description" content="Debug production APIs 3x faster with real-time SQL traces, webhooks, and zero-overhead SDKs." />
  <meta property="og:site_name" content="TraceKit" />
  <meta property="og:image" content="https://example.com/hero.png" />
  <meta name="theme-color" content="#22D3EE" />
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "TraceKit",
    "description": "Developer API observability and latency debugging platform.",
    "aggregateRating": {"@type": "AggregateRating", "ratingValue": "4.9", "ratingCount": "312"},
    "offers": {"@type": "Offer", "price": "19", "priceCurrency": "$"}
  }
  </script>
</head>
<body>
  <section class="hero">
    <h1>Stop guessing why your endpoints slow down in production</h1>
    <p>TraceKit captures every SQL query, webhook retry, and API latency spike in under 2ms overhead. Trusted by 12,000+ developers shipping microservices every day.</p>
    <a href="/start">Start Free Trial</a>
    <img src="https://example.com/dashboard.png" alt="TraceKit live trace dashboard screenshot" />
    <img src="https://example.com/metrics.png" alt="TraceKit latency analytics view" />
  </section>
  <section class="features">
    <h2>Live SQL Tracing</h2>
    <p>Inspect slow database queries directly beside every HTTP request span without digging through logs.</p>
    <h2>Automated Alerting</h2>
    <p>Instead of waiting for customer complaints, get instant Slack webhooks whenever error rates cross 1%.</p>
    <h2>Zero-Config SDK</h2>
    <p>Install the TypeScript or Python SDK in 60 seconds and cut mean-time-to-resolve by 65%.</p>
  </section>
  <section class="code-demo">
    <h2>One-Line Setup</h2>
    <pre><code>import tracekit from "tracekit";
tracekit.init({ service: "billing-api" });</code></pre>
  </section>
  <section class="testimonials">
    <blockquote>TraceKit cut our backend debugging time from hours to minutes every single release.</blockquote>
  </section>
</body>
</html>
"""


def _make_fake_png_bytes(color: tuple[int, int, int]) -> bytes:
    import io
    import numpy as np
    rng = np.random.default_rng(sum(color))
    arr = rng.integers(15, 70, size=(360, 640, 3), dtype=np.uint8)
    arr[40:320, 40:600] = np.clip(arr[40:320, 40:600] + np.array(color, dtype=np.uint8) // 2, 0, 255)
    im = Image.fromarray(arr, mode="RGB")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 30, 610, 330), radius=16, outline=color, width=5)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def main() -> None:
    _RECENT_ARC_MEMORY.clear()

    # 1) Full-page scraper test (mocked HTTP, real HTML parsing + JSON-LD + images + NLP dossier)
    def fake_get(url: str, *args, **kwargs):
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if url.endswith(".png"):
            resp.headers = {"content-type": "image/png"}
            raw = _make_fake_png_bytes((56, 189, 248) if "hero" in url else (52, 211, 153))
            resp.iter_content = lambda chunk_size=16384: [raw]
        else:
            resp.text = RICH_DEV_HTML
            resp.headers = {"content-type": "text/html"}
        return resp

    with patch("app.extractor.requests.get", side_effect=fake_get):
        scraped = scrape_product_url("https://example.com", UPLOADS_DIR)

    assert scraped["product_name"] == "TraceKit"
    assert scraped["site_category"] == "dev_tool", f"Got {scraped['site_category']}"
    assert len(scraped["sections"]) >= 3
    assert len(scraped["features"]) >= 3
    assert len(scraped["code_snippets"]) == 1
    assert len(scraped["quotes"]) == 1
    assert len(scraped["stats"]) >= 3
    assert len(scraped["image_ids"]) >= 2
    assert len(scraped["image_catalog"]) >= 2
    assert len(scraped["keywords"]) >= 5
    print("SCRAPER OK:", scraped["site_category"], "stats:", [s["value"] for s in scraped["stats"]], "imgs:", len(scraped["image_catalog"]))

    # 2) NLP dossier across diverse domains (EdTech, Analytics, Politics)
    edtech_d = analyze_content_dossier(
        title="GATEPrep",
        tagline="910 previous year questions ranked by topic weight for GATE ECE aspirants.",
        full_text="Master syllabus topics with 910 PYQ questions from 2019 to 2026. Practice mock exams, track accuracy up to 92%, and revise weak circuits faster.",
    )
    assert edtech_d["profile"]["primary_category"] == "edtech", edtech_d["profile"]

    pol_d = analyze_content_dossier(
        title="How a Bill Becomes Law",
        tagline="Inside Parliament's legislative process.",
        full_text="First a bill is introduced in parliament by a minister. Next committees debate amendments, while critics warn fast-track votes weaken public oversight.",
    )
    assert pol_d["profile"]["primary_category"] == "politics_policy", pol_d["profile"]
    assert len(pol_d["comparisons"]) >= 1
    print("NLP OK:", edtech_d["profile"]["primary_category"], pol_d["profile"]["primary_category"])

    # 3) Dynamic non-repetition test: 4 consecutive plans on the SAME site MUST rearrange/vary!
    # Also verify merging a user-uploaded image ID preserves it inside scenes!
    user_img = "user_custom_test.png"
    (UPLOADS_DIR / user_img).write_bytes(_make_fake_png_bytes((250, 204, 21)))
    orders: list[tuple[str, ...]] = []
    arcs: list[str] = []
    for var in range(4):
        plan = api_plan_video(
            PlanVideoRequest(
                title=scraped["product_name"],
                tagline=scraped["tagline"],
                raw_text=scraped["raw_text"],
                cta_url=scraped["cta_url"],
                cta_text=scraped["cta_text"],
                features=scraped["features"],
                image_ids=[user_img],
                image_catalog=scraped["image_catalog"],
                dossier=scraped["dossier"],
                mode="product",
                variation=var,
                brain_mode="zero_llm",
            )
        )
        orders.append(tuple(plan["scene_order"]))
        arcs.append(plan["arc_id"])
        assert len(plan["plan_steps"]) >= 4
        assert plan["images_used"] >= 3  # 1 user + 2+ scraped
        assert plan["script_summary"]
        # Validate every planned scene builds cleanly into a full Storyboard!
        sb = build_storyboard(
            PromoRequest(
                product_name=scraped["product_name"],
                tagline=scraped["tagline"],
                cta_url=scraped["cta_url"],
                image_ids=[user_img] + scraped["image_ids"],
                scenes=plan["scenes"],
                voice_enabled=True,
                captions_enabled=True,
            ),
            uploads_dir=UPLOADS_DIR,
        )
        assert len(sb.scenes) == len(plan["scenes"])
        print(f"Plan #{var+1}: arc={plan['arc_id']} order={plan['scene_order']}")

    assert len(set(orders)) >= 3, f"Expected diverse rearranged scene orders, got {orders}"
    assert len(set(arcs)) >= 3, f"Expected diverse arcs, got {arcs}"
    # Cleanup synthetic test images
    for fid in scraped["image_ids"] + [user_img]:
        (UPLOADS_DIR / fid).unlink(missing_ok=True)
    print("PLANNER V9 ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
