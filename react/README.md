# RetailPulse: React site

```powershell
npm ci
npm run build
python -m http.server 8080 --directory dist
```

Open http://localhost:8080. Opening `index.html` directly does not work because browsers block the CSV request.

Edit `app.jsx` or the files in `public/`, then build again. `dist/` is generated, so do not edit it. To publish the site, serve the contents of `dist/` from any static host.

The app loads the full synthetic dataset and recalculates every figure in the browser when you change a filter. A static host sends all records to visitors, so keep the data synthetic.
