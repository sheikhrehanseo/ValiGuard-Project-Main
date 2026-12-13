# ValiGuard console

This standalone Next.js 16 app uses React 19, Tailwind CSS 4, Chart.js, Socket.IO and ethers. The project launcher serves this dashboard on port 3001. Run `start_project.py` from the repository root to start it with Flask.

## Run locally

From this directory, use Node.js 20.9 or later.

```powershell
npm ci
npm run dev
```

Open [the console](http://localhost:3001). The browser requests API and Socket.IO traffic from the dashboard origin. Next.js forwards those requests to Flask on port 5000 during direct access. The existing Nginx configurations route them directly to Flask. Public node status loads before sign-in. Connect a wallet and sign the existing nonce challenge to access protected telemetry. Alert resolution uses the backend's operator permissions.

## Preview with demo data

```powershell
$env:NEXT_PUBLIC_DEMO_MODE = 'true'
npm run dev
```

The **Demo data** label identifies the simulated feed. This preview runs without a backend. Wallet authentication still requires the API. To switch back, stop the dev server, remove the demo environment variable in that shell and restart.

For a different Flask upstream when serving through Next.js, set `VALIGUARD_BACKEND_URL` in this app's `.env.local` or in the launcher's environment. The existing `NEXT_PUBLIC_API_URL` setting also works as the upstream fallback. When using Nginx, configure its backend upstream to match. Optionally set `NEXT_PUBLIC_SUPPORT_EMAIL` to enable email drafts on the contact page. By default, the page copies the support request for sharing. Set these public values before starting development or building for production.

## Verify

```powershell
npm test
npm run build
npm start
```

The build embeds the selected live or demo mode. Fonts are bundled with the app.

Design workflow credit goes to Damir Sokolovsky, author of [unslop](https://heydamir.design/unslop), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
