# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""An order-desk project: a table, a shared type, a tool, an agent with its firewall config, a portal app, two phone
numbers, an external agent and permissions."""

from autessa.cdk import (
    Agent,
    App,
    Column,
    ExternalAgent,
    Grant,
    PhoneNumber,
    Project,
    Role,
    RowLevelSecurity,
    SecretRef,
    Table,
    Tool,
    Type,
    company_role,
    group,
)

project = Project("order-desk", description="Answers order questions by chat and phone.")
model = project.variable("model", default="small")
greeting = project.variable("greeting", default="Hi! How can I help with your order?")

orders = Table(
    project,
    "Orders",
    columns=[
        Column("orderId", "SHORT_TEXT", indexed=True),
        Column("status", "SINGLE_SELECT", options=["open", "shipped", "delivered"]),
        Column("ownerId", "SHORT_TEXT"),
        Column("cardLast4", "SHORT_TEXT"),
    ],
)

Type(project, "OrderStatus", source="types/order_status.as", description="Order status helpers.")

lookup = Tool(
    project,
    "LookupOrder",
    source="tools/lookup_order.as",
    description="Find one order by its id.",
    inputs={"type": "object", "properties": {"orderId": {"type": "string"}}, "required": ["orderId"]},
    # It returns customers' orders, so the agent's limit below counts them, and hidden instructions in a result are stopped.
    disclosure={"returnsSensitiveData": "YES"},
    tool_call_checks={"promptInjectionInResults": "BLOCK"},
)

agent = Agent(
    project,
    "OrderAgent",
    instructions="Help customers track their orders. Never read out card numbers.",
    model=model,
    tools=[lookup],
    table=orders,
    firewall={
        "userInputs": {"promptInjection": "BLOCK"},
        # One person gets at most 20 orders a day.
        "data": {"sensitiveRecordLimits": [{"max": 20, "scope": "PERSON", "window": "DAY"}]},
    },
)

App(project, "Portal", dir="apps/portal", auth={"mode": "COMPANY_MEMBERS"}, agents=[agent], tables=[orders])

# Binds an unrouted company number in area code 415. If there is none, deploy buys one only
# when the stage sets allowPhonePurchase: true and deploy is given --allow-purchase.
PhoneNumber(project, "OrderLine", area_code="415", agent=agent, greeting=greeting)

# A second line answered by your own agent over a websocket. Its firewall config checks the calls. The secret's value is
# set in Autessa; only its name is here.
bridge_token = SecretRef(project, "BridgeToken", name="order-bridge-token")
after_hours = ExternalAgent(
    project,
    "AfterHoursAgent",
    name="After-hours agent",
    firewall={"userInputs": {"promptInjection": "BLOCK"}, "agentResponseChecks": {"secrets": "REDACT"}},
)
PhoneNumber(
    project,
    "AfterHoursLine",
    number="+12065550100",
    external_agent={"url": "wss://agent.example.com/calls", "mode": "AUDIO", "auth_secret": bridge_token,
                    "firewallId": after_hours, "redact_after_call": True},
)

support = Role(project, "Support", permissions=["ORDERS_READ"])
Grant(project, "DevelopersUseAgent", principal=company_role("Developer"), resource=agent, level="USE")
Grant(project, "OpsEditsOrders", principal=group("Operations"), resource=orders, level="EDIT")
RowLevelSecurity(
    project,
    "OwnOrdersOnly",
    table=orders,
    operations=["READ"],
    predicate={"column": "ownerId", "equals": "{{user.id}}"},
    roles=[support],
)
