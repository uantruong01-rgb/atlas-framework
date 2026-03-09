from config import config
import httpx, asyncio

async def test():
    cfg = config.get_llm_config('groq')
    print('Model   :', cfg['model'])
    print('API Key :', cfg['api_key'][:15], '...')
    print('Base URL:', cfg.get('base_url', 'default'))

    headers = {
        'Authorization': f"Bearer {cfg['api_key']}",
        'Content-Type': 'application/json',
    }
    payload = {
        'model': cfg['model'],
        'max_tokens': 100,
        'messages': [{'role': 'user', 'content': 'Say hello'}],
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            'https://api.groq.com/openai/v1/chat/completions',
            headers=headers,
            json=payload,
        )
        print('Status  :', resp.status_code)
        print('Response:', resp.text[:800])

asyncio.run(test())