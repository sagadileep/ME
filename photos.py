# Siya - photos you share with her
# Each photo is shrunk to a sensible size and kept privately: online in the private Supabase storage
# folder, on the laptop in a photos/ folder (kept out of GitHub by .gitignore).

import io
import os
import secrets

import streamlit as st
from PIL import Image, ImageOps

from memory import database, now

BUCKET = "private"
FOLDER = "photos"
MAX_SIDE = 1280     # pixels; big enough to see details, small enough to send quickly


def prepare(uploaded):
    # Any uploaded picture -> upright JPEG bytes, at most MAX_SIDE pixels on its longest side.
    image = ImageOps.exif_transpose(Image.open(uploaded)).convert("RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=85)
    return out.getvalue()


def save_photo(data):
    path = f"{FOLDER}/{now().replace(' ', '_').replace(':', '')}_{secrets.token_hex(3)}.jpg"
    db = database()
    if db:
        db.storage.from_(BUCKET).upload(path, data, {"content-type": "image/jpeg"})
    else:
        os.makedirs(FOLDER, exist_ok=True)
        with open(path, "wb") as file:
            file.write(data)
    return path


@st.cache_data(show_spinner=False, max_entries=200)
def load_photo(path):
    db = database()
    if db:
        return db.storage.from_(BUCKET).download(path)
    with open(path, "rb") as file:
        return file.read()
