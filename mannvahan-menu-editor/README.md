# MannVahan Menu Editor (Prototype)

Upload a photo of a paper menu, let Claude vision extract it as structured data, edit the data, and get a clean server-rendered menu preview. Customers edit data, never pixels.

## Quick start

```bash
cp .env.example .env        # then put your real ANTHROPIC_API_KEY in .env
docker compose up --build   # open http://localhost:8000
```

Or without Docker (Python 3.12):

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

## Flow

1. Upload one menu photo (jpg/png). It is saved to `uploads/`.
2. Claude vision extracts restaurant name, sections and items (name, price, veg, crop location) via tool use.
3. `validators.py` applies code rules: "ASMP" becomes "Market price", "240/280" becomes price variants.
4. You edit names, prices, veg flags or delete items. Each item shows a crop of your original menu.
5. "Generate Preview" saves the data and `render_menu.py` draws the menu image into `outputs/`, shown on the right.

## What's NOT in the prototype

Multi-photo upload, S3, Redis, Postgres, multi-page split, OpenCV quality checks, watermark, admin approval, authentication. Jobs live in an in-memory dict and are lost on restart.

## Tech stack

- Python 3.12, FastAPI, uvicorn
- anthropic SDK (vision + tool use)
- Pillow (mock renderer, cropping)
- jinja2, python-multipart, python-dotenv
- Vanilla JS + inline CSS (no build step)
- Docker + docker compose

## Replacing the renderer

`render_menu.py` is a simple Pillow mock. Swap it for a real renderer as long as the signature stays:

```python
def render(menu: dict, out_path: str) -> str
```

The menu shape is `{restaurant_name, sections:[{title, items:[{name, price, description?, veg, source_crop?, price_variants?}]}]}`.
