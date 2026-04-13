from opencode_client import OpenCodeClient

client = OpenCodeClient('http://127.0.0.1:8880')

session_id = 'ses_27a9424d1ffeS6uGFmBh0CFdXJ'
print('=== 获取 Session 状态 ===')
status = client.get_session_status(session_id)
print(status)
print()

print('=== 获取最近消息 ===')
messages = client.get_session_messages(session_id, 5)
print(f'消息数量: {len(messages)}')
for i, msg in enumerate(messages):
    print(f'--- 消息 {i+1} ---')
    print(f'Role: {msg.get("info", {}).get("role")}')
    parts = msg.get('parts', [])
    for p in parts:
        if p.get('type') == 'text':
            print(f'Text: {p.get("text", "")[:200]}...')
        elif p.get('type') == 'reasoning':
            print(f'Reasoning: {p.get("text", "")[:200]}...')