import io
import json
import time
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image

import app as app_module


def _settings(case_dir):
    root = case_dir / "LEGION"
    return app_module.Settings(
        legion_root=root,
        input_dir=root / "inference_data",
        output_dir=root / "outputs" / "inference",
        infer_script=case_dir / "infer.sh",
        legion_env=case_dir / "env",
        conda_bin=case_dir / "conda",
        static_dir=Path(app_module.__file__).resolve().parent / "static",
        inference_log=case_dir / "logs" / "ui.log",
        infer_mode="classification",
        classifier_script=case_dir / "classify.py",
        classifier_model=case_dir / "clip",
        classifier_checkpoint=case_dir / "best_head.pt",
        classifier_low_threshold=0.56,
        classifier_high_threshold=0.56,
        localization_model=case_dir / "legion_LE",
    )


def _client(case_dir):
    application = app_module.create_app(_settings(case_dir), gpu_checker=lambda: (False, "测试环境无 GPU"))
    return TestClient(application)


def _png_bytes(color=(200, 30, 30)):
    buffer = io.BytesIO()
    Image.new("RGB", (24, 24), color).save(buffer, "PNG")
    return buffer.getvalue()


def test_safe_filename_rejects_paths_and_unsupported_ext():
    assert app_module.safe_filename("demo.PNG") == "demo.PNG"
    for bad in [None, "", ".", "..", "a/b.png", "a\\b.png", "note.txt"]:
        with pytest.raises(HTTPException):
            app_module.safe_filename(bad)


def test_ensure_overlay_marks_mask_area(case_dir):
    image_path = case_dir / "original.png"
    mask_path = case_dir / "mask.png"
    overlay_path = case_dir / "overlay.jpg"
    Image.new("RGB", (20, 20), (20, 20, 20)).save(image_path)
    mask = Image.new("L", (20, 20), 0)
    for x in range(5, 15):
        for y in range(5, 15):
            mask.putpixel((x, y), 255)
    mask.save(mask_path)

    assert app_module.ensure_overlay(image_path, mask_path, overlay_path) is True
    assert overlay_path.is_file()

    overlay = Image.open(overlay_path).convert("RGB")
    inside = overlay.getpixel((10, 10))
    outside = overlay.getpixel((1, 1))
    assert inside[0] > inside[1] + 60 and inside[0] > inside[2] + 60
    assert outside[0] < 90 and outside[1] < 90 and outside[2] < 90


def test_health_reports_unavailable_without_gpu(case_dir):
    response = _client(case_dir).get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["gpu_available"] is False
    assert payload["inference_available"] is False
    assert "测试环境无 GPU" in payload["message"]


def test_upload_validation_and_infer_guard(case_dir):
    client = _client(case_dir)

    ok = client.post("/api/upload", files=[("files", ("demo.png", _png_bytes(), "image/png"))])
    assert ok.status_code == 200
    assert ok.json()["saved"] == ["demo.png"]
    assert "demo.png" in ok.json()["images"]

    duplicate = client.post("/api/upload", files=[("files", ("demo.png", _png_bytes(), "image/png"))])
    assert duplicate.status_code == 409

    bad_ext = client.post("/api/upload", files=[("files", ("note.txt", b"not an image", "text/plain"))])
    assert bad_ext.status_code == 400

    fake_image = client.post("/api/upload", files=[("files", ("fake.png", b"not an image", "image/png"))])
    assert fake_image.status_code == 400

    infer = client.post("/api/infer")
    assert infer.status_code == 503


def test_results_use_matching_explanation_only(case_dir):
    settings = _settings(case_dir)
    client = TestClient(app_module.create_app(settings, gpu_checker=lambda: (False, "no gpu")))
    input_dir = settings.input_dir
    output_dir = settings.output_dir
    input_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    image_path = input_dir / "demo.png"
    Image.new("RGB", (20, 20), (10, 10, 10)).save(image_path)
    time.sleep(0.02)

    result_dir = output_dir / "demo"
    result_dir.mkdir()
    Image.new("L", (20, 20), 255).save(result_dir / "mask.png")
    (result_dir / "classification.json").write_text(
        json.dumps({"filename": "demo.png", "label": "synthetic", "score_synthetic": 0.9}),
        encoding="utf-8",
    )
    (result_dir / "explanation.json").write_text(
        json.dumps({"other.png": "错误解释", "demo.png": "匹配解释"}, ensure_ascii=False),
        encoding="utf-8",
    )

    response = client.get("/api/results")
    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == 1
    assert results[0]["filename"] == "demo.png"
    assert results[0]["explanation"] == "匹配解释"
    assert results[0]["classification"]["label"] == "synthetic"
    assert results[0]["overlay_url"] == "/data/overlay/demo.png"

    # 没有同名键时，不能把别的图片的解释张冠李戴。
    (result_dir / "explanation.json").write_text(json.dumps({"other.png": "错误解释"}, ensure_ascii=False), encoding="utf-8")
    response = client.get("/api/results")
    assert response.json()["results"][0]["explanation"] == ""

    assert client.get("/data/original/demo.png").status_code == 200
    assert client.get("/data/mask/demo.png").status_code == 200
    assert client.get("/data/overlay/demo.png").status_code == 200
    assert client.get("/data/original/../secret.png").status_code == 404