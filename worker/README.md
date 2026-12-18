# Offline OCR

Run npm ci --prefix worker from the project root after installing the Python dependencies. Run python -m worker.runtime to check that a generated scan returns both the expected quantity and word coordinates. The default engine uses Node 22, Tesseract.js and the local English language data package with caching disabled. No OCR service key is needed.

Set OCR_ENGINE to native to use a separately installed Tesseract executable. TESSERACT_CMD selects its path. With OCR_ENGINE=manual, or if recognition is unavailable, transcribe the original using Manual field. Confirm every proposed value against the source. Coordinates are pixel boxes on the rendered page. Mixed-language content requires manual review.

PDFium reads native text first and renders the entire page for OCR if no text exists. Scans are limited to 16 megapixels per image, 50 PDF pages and 20 MB per file. Two recognition processes can run concurrently per API process. Each page has a 30 second offline timeout. Parsing is synchronous. Production performance and queue isolation still require validation.

Hosted imports require UPLOAD_SCANNER to name an absolute native scanner executable. Local Windows staging uses Defender. For a Linux host use clamscan with signatures maintained outside the app. Scanner failures reject the file before extraction.
