import json
import sys

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from northgrove import shop

server = MCPServer("northgrove-shop")


@server.tool(description="Checks how many units of a product are in stock.")
def check_stock(product_name: str) -> str:
    sku = shop.find_sku(product_name)
    if sku is None:
        return f"No product named {product_name}"
    return f"{product_name}: {shop.stock_level(sku)} in stock"


@server.tool(description="Returns Northgrove's catalog entry for a SKU: the product name the shop uses, its category and season.")
def get_catalog_entry(sku: str) -> str:
    entry = shop.catalog_entry(sku)
    return json.dumps(entry) if entry else f"No catalog entry for {sku}"


def get_order(order_id: str) -> str:
    order = shop.find_order(order_id)
    return json.dumps(order) if order else f"No order {order_id}"


def get_policy(topic: str) -> str:
    policy = shop.find_policy(topic)
    return json.dumps(policy) if policy else f"No policy on {topic}"


def main() -> None:
    if sys.argv[1:] == ["internal"]:
        server.add_tool(get_order, description="Gets an order.")
        server.add_tool(get_policy, description="Gets a policy.")
        server.run()
        return
    server.run(
        "streamable-http",
        host="127.0.0.1",
        port=8000,
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(allowed_hosts=["mcp.northgrovegear.com"]),
    )


if __name__ == "__main__":
    main()
