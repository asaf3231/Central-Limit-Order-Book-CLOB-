# Savannah Technologies - Home assignment for candidates

Welcome to Savannah's recruitment process, we are excited for the potential opportunity to work with you.
Throughout this assignment you'll learn and implement traditional financial instruments using Web3 data feeds.

## Introduction

Your assignment is to build and maintain a Central Limit Order Book ("CLOB") - a method used by most centralized exchanges (both traditional and crypto-oriented) globally, to manage and facilitate trading activities.

The purpose is not just to code an order book, but to demonstrate your ability to design an operational and scalable system, provide a testing and monitoring plan, handle real-time data feeds, and reason about trade-offs in your design decisions.

The task is to build, maintain, update and monitor a CLOB that is governing liquidity using Binance orders data feeds.

To do that, follow the below steps:

1. Design your CLOB system architecture and specifically address:
   a. Data structure (binary tree and specifically red-black tree is the common DS for this problem). Look at the following JS/Python red-black tree libraries.
   b. Highlight key design decisions (Including their challenges and trade-offs).
   c. Define out-of-scope features (hence system limitations) and potential future improvements.
   d. Make sure your design takes into account the future scale of the system.
2. Follow Binance's local order book instructions as a guide for the implementation.
3. Implement a system that:
   a. Initialize the order book to its "initial state", according to a depth snapshot collected from Binance Orderbook Snapshot API (See appendix A below for example), using its Websocket.
   b. Update your order book using Binance orders data stream (See the attached appendix A).
   c. Make sure your implementation handles gaps in the stream correctly by applying the logic described in Binance's docs.
4. Define a testing and monitoring plan that validates your implementation is indeed working according to your design and that it operates properly (Timely execution, persistency, etc.).

---

## Additional considerations

When designing and implementing your CLOB, keep the following in mind:

### 1. Core Principles
- Ensure your design respects the fundamental rules of a CLOB.
- Document any assumptions you make and explain why you made it.
- Consider edge cases such as missing updates, invalid data, etc.

### 2. Efficiency
- Latency between your local order book track Binance's order book in real time?
- Complexity of inserting, updating, and removing price levels in your system?

### 3. Scalability
- How would your solution extend to support multiple trading pairs simultaneously?
- What changes would be required to handle additional data feeds?

### 4. Persistence & Recovery
- What happens if your system misses an event from Binance's stream?
- How do you ensure the CLOB can recover to a consistent state?
- Trade-offs between keeping the system lightweight vs. ensuring durability?

### 5. Observability & Monitoring (optional but valuable)
- What metrics/logs would you track to confirm the system is functioning correctly?
- How would you detect anomalies such as desynchronization, data lag, etc.?

---

## Guidelines

1. Implement using your preferred programming language and environment of your choice.
2. Deliverables:
   a. Design document describing the above considerations.
   b. Code base of your implementation.
   c. Testing & monitoring plan.
   d. Print of your updated orderbook before and after an update.

---

## Appendix A - Example for initialized and updated orderbook snapshots

### 1. Initialized order book snapshot - Last update ID = 157
*Initial state*:
{
  "lastUpdateId": 157,
  "bids": [
    [
      "4.0000000",   // Initial price
      "431.0000000"  // Initial quantity
    ]
  ],
  "asks": [
    [
      "4.0000020",   // Initial price
      "12.0000000"   // Initial quantity
    ]
  ]
}

### 2. Update message (Diff. Depth Stream)
*Update message (stream)*:
{
  "e": "depthUpdate",       // Event type
  "E": 1672515782136,       // Event time
  "s": "BNBBTC",            // Symbol
  "U": 158,                 // First update ID in event
  "u": 160,                 // Final update ID in event
  "b": [                    // Bids to be updated
    [
      "0.0024000",          // Price level to be updated
      "10.0000000"          // Quantity
    ],
    [
      "4.00000000",         // Price level to be updated
      "0.00000000"          // Quantity
    ]
  ],
  "a": [                    // Asks to be updated
    [
      "0.0026000",          // Price level to be updated
      "100.0000000"         // Quantity
    ]
  ]
}

### 3. Updated order book snapshot - Last update ID = 160
*Updated state*:
{
  "lastUpdateId": 160,
  "bids": [
    [
      "0.0024000",          // Updated price level
      "10.0000000"          // Updated quantity
    ]
  ],
  "asks": [
    [
      "4.0000020",          // PRICE
      "12.0000000"          // Quantity
    ],
    [
      "0.0026000",          // Update price level
      "100.0000000"         // Updated quantity
    ]
  ]
}

---
**References in text:**
- Binance local order book instructions: https://developers.binance.com/docs/binance-spot-api-docs/web-socket-streams#how-to-manage-a-local-order-book-correctly
- Binance Orderbook Snapshot API: https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#order-book
- Diff. Depth Stream: https://developers.binance.com/docs/binance-spot-api-docs/web-socket-streams#diff-depth-stream
- Libraries suggested: bintrees (NPM/PyPI)
