import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

SEARCH_URL = "https://www.puc.pa.gov/search/document-search/?DocketNumber=&ReferenceDocketNumber=&eFilingConfirmationNumber=&CaseType=&PublicMeetingFromDate=&PublicMeetingToDate=&DocumentReceivedFromDate=&DocumentReceivedToDate=&DocumentServedFromDate=&DocumentServedToDate=&DocumentTitle=&DocumentType=&UtilityCode=&UtilityName=&UtilityType=2842707&ufprt=B31C3664AEDA3EA43C1B73036FA1AB93A779E733DB4A1C285376674325CF19A50C06B7A3B6F90212FC49D5C19E3CA57BC07B7A7FF7F49A806D9655CC0D07A66B5235CD168887D335BB72DBE67AA88249FBD7A91EFA0B1E82DB281E5A55B89DA9FD72EA4FD6032F9059794FE43D27575BA378E2EAE2D223C3B549961AF9B9435F14E4FA38FB8D7A00B3F1186DFFC77355F676B7536D2524A16BDE2B91FFA7F8C8CAFCDF19C0F69B6FC40B32A9526E624F858653BB80CE762DF10DE6734FD3CF60#search-results"

DOWNLOAD_DIR = "downloads_pa"

def fetch_search_results():
    resp = requests.get(SEARCH_URL) # GET request
    resp.raise_for_status() # raise an exception for bad status codes
    return resp.text

def parse_document_links(html):
    soup = BeautifulSoup(html, "html.parser")
    links = []
    
    for a in soup.find_all("a", href=True): # get every <a> element with an href attribute
        href = a["href"]
        text = a.get_text(strip=True)
        
        if any(href.lower().endswith(ext) for ext in [".pdf", ".doc", ".docx"]):
            links.append({
                "title": text or "document",
                "url": urljoin("https://www.puc.pa.gov", href)
            })

    return links

def safe_filename(name):
    # make a filesystem-safe filename
    bad = '<>:"/\\|?*'
    for ch in bad:
        name = name.replace(ch, "_")
    return name[:80]  # keep it short-ish

def download_file(url, title, folder, idx):
    os.makedirs(folder, exist_ok=True)
    r = requests.get(url) 
    r.raise_for_status()

    # try to infer extension from URL
    parsed = urlparse(url)
    if "." in os.path.basename(parsed.path):
        ext = os.path.basename(parsed.path).split(".")[-1]
    else:
        # default
        ext = "pdf"

    filename = f"{idx:02d}_{safe_filename(title)}.{ext}"
    path = os.path.join(folder, filename)

    with open(path, "wb") as f:
        f.write(r.content)

    print(f"[OK] Saved {path}")

def main():
    html = fetch_search_results()
    links = parse_document_links(html)

    # Take first 2 unique links
    count = 0
    for i, link in enumerate(links):
        if count >= 2:
            break
        try:
            download_file(link["url"], link["title"], DOWNLOAD_DIR, count + 1)
            count += 1
        except Exception as e:
            print(f"[WARN] skipping {link['url']}: {e}")

    print("Done.")

if __name__ == "__main__":
    main()
