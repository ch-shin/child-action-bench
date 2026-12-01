"""Exercise the ChildPlay Studio in headless Chromium and save evidence."""

import argparse
from contextlib import contextmanager
from hashlib import file_digest
import json
from pathlib import Path
from threading import Thread

from .eval_harness import KIT
from .interactive_demo import StudioServer


@contextmanager
def serve():
    with StudioServer(("127.0.0.1", 0), live=False, device="cpu") as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


def smoke(output):
    from playwright.sync_api import expect, sync_playwright

    output.mkdir(parents=True, exist_ok=True)
    screenshot = output / "studio_v2b_screenshot.png"
    errors = []
    with serve() as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(
            viewport={"width": 1480, "height": 1050}, device_scale_factor=1
        )
        page.on("pageerror", lambda error: errors.append(str(error)))
        assert page.goto(url).ok
        api = page.request
        legacy = api.get(url + "/api/meta").json()
        assert legacy["mode"] == "replay-only"
        meta = api.get(url + "/api/v2b/meta").json()
        assert sum(map(len, meta["groups"].values())) == 48
        assert len(meta["homes"]) == 35 and len(meta["lights"]) == 5
        expect(page.locator("#showcase")).to_be_visible()
        expect(page.locator("#suite-counts")).to_contain_text("48 scenarios")
        for group, scenarios in meta["groups"].items():
            page.locator("#suite-group").select_option(group)
            expect(page.locator("#suite-scenario option")).to_have_count(len(scenarios))
            page.locator("#suite-scenario").select_option(scenarios[-1])
        partial = api.get(
            url + "/media/v2b/locomotion.webm", headers={"Range": "bytes=0-31"}
        )
        assert partial.status == 206 and len(partial.body()) == 32
        assert api.get(url + "/media/v2b/unknown.png").status == 404
        page.locator("#suite-home").select_option(meta["homes"][-1]["id"])
        page.wait_for_function(
            "document.querySelector('#suite-home-head').naturalWidth === 360"
        )
        page.locator("#suite-light").select_option(
            next(
                light for light in meta["lights"] if light != meta["homes"][-1]["light"]
            )
        )
        expect(page.locator("#suite-home-caption")).to_contain_text("live resets")
        for channel in meta["channels"]:
            with page.expect_response(
                lambda response: f"channel={channel}" in response.url
            ) as request:
                page.locator("#suite-channel").evaluate(
                    "(el, value) => { el.value = value; el.onchange(); }", channel
                )
            assert request.value.ok
        assert api.get(url + "/api/v2b/buffer?channel=instance&frame=12").status == 400
        assert api.get(url + "/api/v2b/graph").json()["schema_version"] == 1
        assert api.get(url + "/media/v2b/qa-previews.png").ok
        answers = 0
        for row in meta["qa"]:
            assert "answer" not in row
            page.locator("#suite-qa").select_option(row["id"])
            expect(page.locator("#suite-question")).to_have_text(row["question"])
            expect(page.locator("#suite-qa-images > div")).to_have_count(row["frames"])
            scores = []
            for answer in row["options"]:
                with page.expect_response(
                    lambda response: response.url.endswith("/api/v2b/answer")
                ) as request:
                    page.locator("#suite-answers").get_by_role(
                        "button", name=answer, exact=True
                    ).click()
                correct = request.value.json()["correct"]
                scores.append(correct)
                expect(page.locator("#suite-feedback")).to_contain_text(
                    "1/1" if correct else "0/1"
                )
                answers += 1
            assert sum(scores) == 1
        assert api.post(url + "/api/v2b/reset", data={}).status == 409
        expect(page.locator("#suite-live-write")).to_be_hidden()
        page.get_by_role("tab", name="Live Simulator", exact=False).click()
        expect(page.locator("#overlay option")).to_have_count(3)
        page.get_by_role("tab", name="Same-Tick", exact=False).click()
        if legacy["scenarios"]:
            expect(page.locator("#scrub-grid img[src]")).to_have_count(8)
        page.get_by_role("tab", name="Videos & Benchmark Results").click()
        expect(page.locator("#video")).to_be_visible()
        page.get_by_role("tab", name="v2b Showcase").click()
        page.locator("#suite-group").select_option("Locomotion")
        page.locator("#suite-channel").select_option("instance")
        qa = next(row for row in meta["qa"] if row["family"] == "Q4")
        page.locator("#suite-qa").select_option(qa["id"])
        page.locator("#suite-video").evaluate(
            "video => { video.muted = true; return video.play(); }"
        )
        page.wait_for_function("document.querySelector('#suite-video').currentTime > 0")
        page.locator("#suite-video").evaluate("video => video.pause()")
        page.locator("#suite-light").select_option(meta["homes"][-1]["light"])
        page.wait_for_function(
            "document.querySelector('#suite-buffer').naturalWidth === 384"
        )
        expect(page.locator("#suite-error")).to_be_empty()
        expect(page.locator("#startup")).to_be_empty()
        assert errors == []
        page.screenshot(path=screenshot, full_page=True, animations="disabled")
        with screenshot.open("rb") as stream:
            sha = file_digest(stream, "sha256").hexdigest()
        receipt = {
            "status": "passed",
            "mode": legacy["mode"],
            "gpu_used": False,
            "browser": f"Chromium {browser.version}",
            "scenarios": 48,
            "homes": 35,
            "lighting_presets": 5,
            "hybrid_channels": len(meta["channels"]),
            "qa_examples": len(meta["qa"]),
            "qa_answers_checked": answers,
            "core_scrubber_cells": 8 if legacy["scenarios"] else 0,
            "core_attention_choices": 3,
            "live_reset_replay_only_status": 409,
            "media_range_status": partial.status,
            "video_playback": True,
            "browser_errors": errors,
            "screenshot_sha256": sha,
        }
        browser.close()
    (output / "studio_v2b_smoke.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=KIT)
    print(json.dumps(smoke(parser.parse_args().output), indent=2))


if __name__ == "__main__":
    main()
