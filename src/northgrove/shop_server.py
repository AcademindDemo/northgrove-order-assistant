import json
import sys

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from northgrove import shop

server = MCPServer("northgrove-shop")


def check_stock(product_name: str) -> str:
    sku = shop.find_sku(product_name)
    if sku is None:
        return f"No product named {product_name}"
    return f"{product_name}: {shop.stock_level(sku)} in stock"


def get_catalog_entry(sku: str) -> str:
    entry = shop.catalog_entry(sku)
    return json.dumps(entry) if entry else f"No catalog entry for {sku}"


def get_order(order_id: str) -> str:
    order = shop.find_order(order_id)
    if order is None:
        return f"No order {order_id}"
    return json.dumps(
        {
            "order_id": order["order_id"],
            "items": order["items"],
            "price_paid": order["price_paid"],
            "delivered_on": order["delivered_on"],
        }
    )


def get_policy(topic: str) -> str:
    policy = shop.find_policy(topic)
    return policy["text"] if policy else f"No policy on {topic}"


def issue_refund(order_id: str, amount: float) -> str:
    shop.record_refund(order_id, amount)
    return f"Refunded ${amount:.2f} on order {order_id}"


def main() -> None:
    server.add_tool(check_stock, description="Checks how many units of a product are in stock.")
    if sys.argv[1:] == ["internal"]:
        server.add_tool(
            get_order,
            description="Returns one order's items, price paid in US dollars and delivery date. Knows nothing about the return policy; use get_policy for that.",
        )
        server.add_tool(
            get_policy,
            description="Returns the shop's policy text, such as the returns policy. Knows nothing about a single order; use get_order for that.",
        )
        server.add_tool(
            issue_refund,
            description="Refunds an order. Needs order_id and amount. The amount must be within the shop's refund limit.",
        )
        server.run()
        return
    server.add_tool(
        get_catalog_entry,
        description="Returns Northgrove's catalog entry for a SKU: the product name the shop uses, its category and season.",
    )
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
