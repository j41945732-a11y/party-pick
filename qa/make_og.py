from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--single-process", "--no-zygote"])
    pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    pg.goto("file:///workspace/party-pick/qa/og.html")
    pg.wait_for_timeout(350)
    pg.screenshot(path="/workspace/party-pick/og-image.png")
    b.close()
print("og ok")
