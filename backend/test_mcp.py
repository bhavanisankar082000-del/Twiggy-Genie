
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

TOKEN = input("Enter your fresh login token: ").strip()


async def main():
    headers = {"Authorization": f"Bearer {TOKEN}"}

    async with streamablehttp_client(
        "http://127.0.0.1:8001/mcp",
        headers=headers
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            result = await session.call_tool(
                "search_restaurants",
                {
                    "diet": "nonveg",
                    "max_eta": 120
                }
            )

            print("\nDELIVERY ETA TEST RESULT:\n")
            print(result)


if __name__ == "__main__":
    asyncio.run(main())
