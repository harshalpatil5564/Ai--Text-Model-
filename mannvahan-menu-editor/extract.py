"""Claude vision extraction. ANTHROPIC_API_KEY is loaded by app.py (python-dotenv)."""
import base64
import io
import os

from anthropic import Anthropic
from PIL import Image, ImageOps

import validators

DEFAULT_MODEL = "claude-sonnet-4-5-20250929"

SAVE_MENU_TOOL = {
    "name": "save_menu",
    "description": "Save the structured menu extracted from the photo.",
    "input_schema": {
        "type": "object",
        "properties": {
            "restaurant_name": {"type": "string"},
            "sections": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "price": {
                                        "type": "string",
                                        "description": "Price exactly as printed, e.g. '240', '240/280', 'ASMP'.",
                                    },
                                    "description": {"type": "string"},
                                    "veg": {"type": "boolean"},
                                    "source_crop": {
                                        "type": "object",
                                        "description": "Normalized (0-1) bounding box of this item on the image.",
                                        "properties": {
                                            "x": {"type": "number"},
                                            "y": {"type": "number"},
                                            "w": {"type": "number"},
                                            "h": {"type": "number"},
                                        },
                                        "required": ["x", "y", "w", "h"],
                                    },
                                },
                                "required": ["name", "price", "veg", "source_crop"],
                            },
                        },
                    },
                    "required": ["title", "items"],
                },
            },
        },
        "required": ["restaurant_name", "sections"],
    },
}

PROMPT = """This is a photo of a restaurant's paper menu. Extract it by calling the save_menu tool.

- restaurant_name: the restaurant's name as printed (empty string if not visible).
- sections: in reading order, each with its printed title and its items.
- For every item give: name, price as TEXT exactly as printed (keep '240/280' or 'ASMP' as-is),
  veg (true for vegetarian, false for non-vegetarian; use green/red dots or the section context,
  make your best guess if unclear), and an optional short description if one is printed.
- source_crop: the normalized bounding box (values between 0 and 1, relative to the WHOLE image,
  x/y = top-left corner, w/h = width/height) tightly around the line(s) where that item appears.
Do not invent items. Do not translate names."""


def _image_b64(path: str) -> str:
    """Load, fix phone-photo rotation, downscale and encode as JPEG base64."""
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    img.thumbnail((1568, 1568))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return base64.standard_b64encode(buf.getvalue()).decode()


def extract_menu(path: str) -> dict:
    client = Anthropic()  # reads ANTHROPIC_API_KEY from env
    response = client.messages.create(
        model=os.getenv("ANTHROPIC_MODEL", DEFAULT_MODEL),
        max_tokens=8000,
        tools=[SAVE_MENU_TOOL],
        tool_choice={"type": "tool", "name": "save_menu"},
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": _image_b64(path),
                        },
                    },
                    {"type": "text", "text": PROMPT},
                ],
            }
        ],
    )

    menu = None
    for block in response.content:
        if block.type == "tool_use" and block.name == "save_menu":
            menu = block.input
            break
    if menu is None:
        raise RuntimeError("Claude did not return a menu")

    menu.setdefault("restaurant_name", "")
    menu.setdefault("sections", [])
    return validators.apply_rules(menu)
