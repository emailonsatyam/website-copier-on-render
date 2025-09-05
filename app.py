import os, shutil, zipfile, uuid
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from site_copier import crawl

# Render will mount a persistent disk to /data (configured in render.yaml)
BASE_DIR = os.environ.get("DATA_DIR", "/data")
os.makedirs(BASE_DIR, exist_ok=True)

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="templates"), name="static")

def zip_dir(src_dir, zip_path):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(src_dir):
            for f in files:
                full = os.path.join(root, f)
                rel = os.path.relpath(full, src_dir)
                z.write(full, rel)

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/crawl", response_class=HTMLResponse)
def do_crawl(
    request: Request,
    url: str = Form(...),
    depth: int = Form(2),
    max_pages: int = Form(120),
    render: str = Form("off"),
):
    job_id = str(uuid.uuid4())[:8]
    job_dir = os.path.join(BASE_DIR, f"job_{job_id}")
    out_dir = os.path.join(job_dir, "site")
    zip_path = os.path.join(job_dir, "site.zip")
    os.makedirs(out_dir, exist_ok=True)

    use_render = (render == "on")
    try:
        crawl(url, out_dir, max_pages=max_pages, depth=depth, render=use_render, delay=0.0)
        zip_dir(out_dir, zip_path)
    except Exception as e:
        try: shutil.rmtree(job_dir)
        except: pass
        return HTMLResponse(f"<h2>Failed: {e}</h2><p><a href='/'>Back</a></p>", status_code=500)

    download_url = f"/download/{job_id}"
    return HTMLResponse(f"""
        <h2>Done!</h2>
        <p><a href="{download_url}">Download ZIP</a></p>
        <p><a href="/">New crawl</a></p>
    """)

@app.get("/download/{job_id}")
def download(job_id: str):
    job_dir = os.path.join(BASE_DIR, f"job_{job_id}")
    zip_path = os.path.join(job_dir, "site.zip")
    if not os.path.exists(zip_path):
        return HTMLResponse("<h2>Not found</h2>", status_code=404)
    return FileResponse(zip_path, filename=f"site_{job_id}.zip", media_type="application/zip")

