from rich import print
from agentic_ai import agent_response

print("[green]Restaurant Agent AI[/green]")

while True:
    u=input("\nUser: ")
    if u=="exit":break
    print("AI:",agent_response(u))
