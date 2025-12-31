# Walkthrough: Indian Bargaining AI Agent

I have successfully built the **Indian Bargaining AI Agent**, a Python-based system capable of negotiating prices with the authentic persona of "Ramesh" (Savvy Middle-Class Buyer).

## 1. Core Logic & Architecture
The agent is built on four modular components:
*   `config.py`: Defines key data structures including **Seller Types** (Rigid, Emotional, Urgent) and **Resistance Levels**.
*   `strategy.py`: The mathematical brain. It calculates:
    *   **Opening Offers**: 40-50% of ask (The Low Ball).
    *   **Counters**: Adaptive increments (2% for Urgent sellers, 10% for Normal).
    *   **Walk Away Logic**: Triggers if price remains >120% of target after 4 rounds.
    *   **Confidence Score**: A probability score (0-100%) based on price gap and seller flexibility.
*   `agent.py`: Orchestrates the flow, manages **Conversation Memory**, and generates **Hinglish** responses.
*   `main.py`: A simulation runner to test various real-world scenarios.

## 2. Key Features Implemented

### A. Persona "Ramesh"
The agent speaks authentic Hinglish using templates like:
> *"Na aapka na mera, 500 done karte hain."*
> *"Arre baap re! Itna mehenga?"*

### B. Smart Seller Detection
It analyzes seller messages to classify them:
*   **Urgent Seller** ("Jaldi", "Cash"): Agent squeezes price hard.
*   **Emotional Seller** ("Family", "Loss"): Agent becomes respectful but firm.
*   **Rigid Seller** ("Fixed", "Policy"): Agent tries one last target price before walking away.

### C. The "Walk Away & Re-entry"
If the seller is stubborn, the agent **Walks Away**.
If the seller calls back (simulated), the agent detects **Re-entry** and says:
> *"Dekho wapas aaya hoon izzat rakhne ke liye. Rate wahi rahega."* (I came back for respect, but price stays same).

### D. Confidence Score
After every turn, the agent predicts success:
> `[Confidence: 72% (Good price movement, High urgency)]`

## 3. How to Run
1.  Navigate to the project folder:
    ```bash
    cd indian_bargaining_agent
    ```
2.  Run the simulation:
    ```bash
    python main.py
    ```

## 4. Verification Results
I tested the agent with:
1.  **Mobile Shop (Urgent Seller)**: Agent successfully detected urgency and offered cash for a lower price.
2.  **Furniture Market (Stubborn Seller)**: Agent walked away when price was too high, then handled the callback effectively.
