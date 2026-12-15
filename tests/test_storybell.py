"""Run with python -m unittest discover -s tests. No network or GPU required."""

import base64
import json
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import soundfile
from PIL import Image

import pipeline
from book import (LANGUAGES, GentlePrompt, add_scenes, art_prompt, checked_story,
                  read_story, validate)
from translation import MODELS, TO_ENGLISH, english_idea

ASSETS = Path(__file__).resolve().parents[1] / "assets"
REQUEST = {"idea": "A late owl", "language": "en", "age": "6–8", "length": 4}
STORY = """Title: Owl finds her way
1. The little owl was late for school.
2. She asked a fox to show her the way.
3. He drew a map with his tail in the sand.
4. She found her friends reading a book under a tree."""
SCENES = """A young owl wearing a red coat.
1. An owl looks at a clock.
2. She sees a friendly fox.
3. The fox draws a path in the sand.
4. The owl joins a group of owlets under an oak tree."""


def events(**overrides):
    return [json.loads(v) for v in pipeline.generate(json.dumps(REQUEST | overrides))]


class StoryTests(unittest.TestCase):
    def test_validate(self):
        for lang in LANGUAGES:
            self.assertEqual(validate("  A  blue\nboat  ", lang, "3–5", 8), "A blue boat")
        for bad in [{"idea": None}, {"idea": " "}, {"idea": "x"*401}, {"length": 4.0},
                    {"length": 14}, {"language": "zz"}, {"language": []}, {"age": "99"}]:
            with self.subTest(bad=bad):
                self.assertIn("error", events(**bad)[0])

    def test_danish_prompts_are_translated_before_writing(self):
        idea = "En lille kanin finder en blå paraply og hjælper en fugl hjem i regnen."
        with patch("translation.translate_lines", return_value=["A rabbit with an umbrella"]) as translate:
            self.assertEqual(english_idea(idea), "A rabbit with an umbrella")
            self.assertEqual(english_idea("A rabbit in the rain."), "A rabbit in the rain.")
            translate.assert_called_once_with(TO_ENGLISH, [idea])

    def test_completeness(self):
        for invalid in [STORY.replace("4. ", "6. "), STORY.replace("owl", "<b>owl</b>"),
                        STORY.split("4.")[0], STORY + "\n5. The end.",
                        STORY.split("4.")[0] + "4. The little owl was late for school."]:
            with self.assertRaises(ValueError):
                read_story(invalid, "en", 4)
        with self.assertRaisesRegex(ValueError, "language"):
            read_story(STORY, "it", 4)
        with self.assertRaises(GentlePrompt):
            read_story("DECLINE", "en", 4)

    def test_reference(self):
        book = add_scenes(read_story(STORY, "en", 4), SCENES)
        self.assertIn("red coat", art_prompt(book, 0))
        self.assertIn("reference", art_prompt(book, 1))
        self.assertIn("path in the sand", art_prompt(book, 2))

    def test_invalid_requests_never_reach_writer(self):
        with patch("pipeline.write") as writer:
            for body in ["{", "null", "[]", "{}", 1, "x" * 4001]:
                self.assertIn("error", json.loads(next(pipeline.generate(body))))
            writer.assert_not_called()

    def test_stages_and_language(self):
        story = add_scenes(read_story(STORY, "en", 4), SCENES)
        with (patch("pipeline.write", return_value=story),
              patch("pipeline.translate", return_value=story) as translator,
              patch("pipeline.paint", return_value=[b"image"] * 4),
              patch("pipeline.speak", return_value=[b"audio"] * 4) as speaker):
            result = events(language="da")
            self.assertEqual([e["stage"] for e in result[:-1]], [0, 1, 2])
            translator.assert_called_once_with(story, "da")
            speaker.assert_called_once_with([p["text"] for p in story["pages"]], "da")
            book = result[-1]["book"]
            self.assertEqual(book["lang"], "da")
            self.assertEqual(len(book["pages"]), 4)
            self.assertTrue(book["pages"][0]["audio"].startswith("data:audio/mpeg;"))
            self.assertNotEqual(events()[-1]["book"]["id"], book["id"])

    def test_recover_when_speech_fails(self):
        with (patch("pipeline.write", return_value=add_scenes(read_story(STORY, "en", 4), SCENES)),
              patch("pipeline.paint", return_value=[b"art"] * 4),
              patch("pipeline.speak", side_effect=RuntimeError("quota exceeded"))):
            book = events()[-1]["book"]
            self.assertIn("without sound", book["warning"])
            self.assertTrue(all(p["image"] and not p["audio"] for p in book["pages"]))

    def test_no_model_errors_leak_or_start_next_step(self):
        with (patch("pipeline.write", side_effect=RuntimeError("confidential")),
              patch("pipeline.paint") as paint):
            self.assertNotIn("confidential", events()[-1]["error"])
            paint.assert_not_called()

    def test_samples(self):
        self.assertEqual(set(MODELS), set(LANGUAGES) - {"en"})
        for code in LANGUAGES:
            path = ASSETS / ("sample.json" if code == "en" else f"sample-{code}.json")
            example = json.loads(path.read_text())
            pages = example["pages"]
            self.assertEqual(len(pages), 4)
            checked_story(example["title"], [p["text"] for p in pages], code)
            for page in pages:
                data = BytesIO(base64.b64decode(page["audio"].split(",")[1], validate=True))
                self.assertGreater(soundfile.info(data).duration, 1.0)
                if code == "en":
                    data = BytesIO(base64.b64decode(page["image"].split(",")[1], validate=True))
                    with Image.open(data) as image:
                        self.assertEqual(image.size, (768, 672))
                        image.verify()


if __name__ == "__main__":
    unittest.main()
