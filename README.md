# Ganpati Steel website

## Run locally

Install Python 3.9 or newer, then open a terminal in this folder and run:

```powershell
python server.py
```

Open [http://127.0.0.1:4173](http://127.0.0.1:4173). Stop the server with
Ctrl+C. To use a different port, run `python server.py 8000`.

## Check the website on your phone

1. Connect your phone and computer to the same trusted Wi-Fi network.
2. On your computer, run `python server.py 4174 --host 0.0.0.0`.
3. In PowerShell, run `ipconfig` and find the computer's IPv4 address under
   its active Wi-Fi adapter (for example, `192.168.1.25`).
4. On your phone, open `http://192.168.1.25:4174`, replacing the example
   address with your computer's IPv4 address.

If Windows asks, allow Python through the firewall on private networks. Stop
the server with Ctrl+C when finished. Only expose the development server on a
trusted private network, not public Wi-Fi.

No third-party packages or build step are required.

## Project structure

```text
data/
  catalogue.json       Product catalogue
  redirects.json       Legacy URL redirects
static/
  css/style.css        Site styles
  images/              Product and page images
  js/app.js            Browser interactions
  media/               Homepage video and attribution
server.py              Local Python web server and page routes
```


## Publish on Netlify

For a Git-connected deploy, Netlify reads the build command and publish directory
from netlify.toml. It uses the production URL supplied by Netlify to generate
absolute canonical URLs, social image URLs, and sitemap.xml.

For a manual upload, build into a new directory using
python build_netlify.py --output publish --url https://YOUR-SITE.netlify.app
and upload the contents of publish. Rebuild with the HTTPS custom domain after
switching domains. The live quote form opens a prefilled WhatsApp chat, and the
customer sends the message in WhatsApp.
