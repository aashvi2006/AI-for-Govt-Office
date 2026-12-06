"""Generate local-only demo configuration, preserving an existing .env."""
from pathlib import Path
import secrets
p = Path(__file__).resolve().parents[1]/'.env'
if p.exists():
    print('Existing .env preserved.')
else:
    p.write_text('JWT_SECRET='+secrets.token_hex(48)+'\nENABLE_DEMO_ACCOUNTS=true\nGEMINI_API_KEY=\nGEMINI_MODEL=gemini-3.5-flash-lite\nBIND_ADDRESS=127.0.0.1\n')
    print('Local demo .env created. Set GEMINI_API_KEY before live extraction.')
