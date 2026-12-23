import asyncio
import sys


from mcp import Client, StdioServerParameters

def first_text(result) -> str:
    return result.content[0].text if result.content else "(no content)"

async def main() -> None:
    query = " ".join(sys.argv[1:]) or "QueuePool limit TimeoutError"
    server = StdioServerParameters(command=sys.executable, args=["-m", "app.mcp_server"])

    async with Client(server) as client:
        print("server:   ", client.server_info.name)
        print("tools:    ", [tool.name for tool in (await client.list_tools()).tools])
        print("resources:", [t.uri_template for t in (await client.list_resource_templates()).resource_templates])
        print("prompts:  ", [p.name for p in (await client.list_prompts()).prompts])

        print("\n--- list_documents(kind='runbook')")
        print(first_text(await client.call_tool("list_documents", {"kind": "runbook"}))[:500])

        print(f"\n--- search_runbooks({query!r})")
        print(first_text(await client.call_tool("search_runbooks", {"query": query}))[:800])

        print("\n--- read kb://documents/RB-OLD-007")
        document = await client.read_resource("kb://documents/RB-OLD-007")
        print(document.contents[0].text[:250])


if __name__ == "__main__":
    asyncio.run(main())

    
