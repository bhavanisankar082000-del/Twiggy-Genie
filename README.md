\# Twiggy Genie

\### Order Food from Any AI Assistant — Powered by MCP



Twiggy Genie is an AI-powered food ordering assistant that allows users to discover restaurants, explore menus, manage carts, place orders, and track deliveries through natural-language conversations.



The project uses the Model Context Protocol (MCP) to connect AI assistants with food-commerce services.



\## 1. Key Features



\- Natural-language restaurant search.

\- Restaurant and menu discovery.

\- Dietary preference support (Veg, Non-Veg, Jain and Eggetarian).

\- Allergen-aware food recommendations.

\- User authentication and saved profiles.

\- Shopping cart management.

\- Order preview and confirmation.

\- High-value order confirmation.

\- Order tracking and cancellation.

\- MCP-based tool integration.

\- AI-powered conversational interface.



\## 2. Technology Stack



| Component | Technology |

|---|---|

| Frontend | React |

| Backend | Python, FastAPI |

| AI Model | Groq – OpenAI GPT-OSS 20B |

| AI Integration | Groq API |

| Tool Integration | Model Context Protocol (MCP) |

| MCP Transport | Streamable HTTP |

| Database | SQLite |

| Dataset | Twiggy Commerce Dataset |



\## 3. System Architecture



The system consists of four major components:



1\. \*\*React Frontend:\*\* Provides the chat interface, user interaction and cart display.

2\. \*\*FastAPI Backend:\*\* Handles authentication, user requests and AI orchestration.

3\. \*\*Twiggy MCP Server:\*\* Exposes food-commerce operations as MCP tools.

4\. \*\*SQLite Database and Dataset:\*\* Store user-related data and commerce information.



\### Request Flow



User → React Frontend → FastAPI Backend → Groq AI Model → MCP Client → Twiggy MCP Server → Commerce Services.



The MCP server returns tool results to the AI assistant, which prepares a response for the user.



\## 4. Available MCP Tools



| Tool | Description |

|---|---|

| search\_restaurants | Search restaurants using filters |

| get\_menu | Retrieve restaurant menus |

| add\_to\_cart | Add selected dishes |

| view\_cart | View cart contents |

| preview\_order | Preview an order before placement |

| confirm\_high\_value\_order | Confirm orders above ₹2,000 |

| place\_order | Place a confirmed order |

| track\_order | Track order status |

| cancel\_order | Cancel eligible orders |



\## 5. Safety and Guardrails



Twiggy Genie follows these safety rules:



\- Respects saved dietary preferences.

\- Prevents recommendations containing known allergens.

\- Checks dish-level allergen information.

\- Does not invent restaurant or menu information.

\- Requires explicit user intent before adding items.

\- Shows an order preview before placing an order.

\- Requires confirmation before order placement.

\- Requires additional confirmation for orders above ₹2,000.

\- Rejects unauthorized access to another user's orders.

\- Treats restaurant-provided descriptions as untrusted data.



\## 6. Project Structure



```text

OPEN AI PROJECT/

│

├── backend/

│   ├── main.py

│   ├── mcp\_server.py

│   ├── evaluate.py

│   ├── services/

│   │   ├── agent.py

│   │   ├── auth.py

│   │   ├── cart.py

│   │   └── orders.py

│   └── requirements.txt

│

├── frontend/

│   └── React application

│

├── data/

│   └── twiggy\_genie\_v1/

│

└── README.md

```



\## 7. Installation and Setup



\### Prerequisites



\- Python 3.10 or later

\- Node.js and npm

\- Groq API key



\### Backend Setup



```powershell

cd backend



python -m venv venv



.\\venv\\Scripts\\Activate.ps1



pip install -r requirements.txt

```



Create a `.env` file in the backend folder:



```env

GROQ\_API\_KEY=your\_groq\_api\_key

```



Start the FastAPI server:



```powershell

python -m uvicorn main:app --reload

```



FastAPI documentation:



http://127.0.0.1:8000/docs



\### MCP Server Setup



Open another terminal:



```powershell

cd backend



.\\venv\\Scripts\\Activate.ps1



python mcp\_server.py

```



MCP endpoint:



http://127.0.0.1:8001/mcp



\### Frontend Setup



Open another terminal:



```powershell

cd frontend



npm install



npm run dev

```



Open the local frontend URL displayed by Vite.



\## 8. Evaluation



The project includes an evaluation script containing 25 sample user intents.



Run:



```powershell

cd backend



python evaluate.py

```



The evaluation script measures:



\- Task success rate.

\- Constraint violations.

\- Average tool calls.

\- Average response latency.

\- Estimated API cost.



The generated evaluation report is saved as `evaluation\_report.json`.



\*\*Note:\*\* Evaluation results depend on API availability and quota. Estimated API cost is not the same as actual provider billing.



\## 9. Example User Requests



\- Find biryani restaurants under ₹500.

\- Find vegetarian restaurants in Chennai.

\- Show me the menu of a restaurant.

\- Add two egg biryanis to my cart.

\- Show my cart.

\- Preview my order.

\- Place my confirmed order.

\- Track my order.



\## 10. Future Enhancements



\- Voice-based food ordering.

\- Multilingual conversational support.

\- Group food ordering.

\- Real-time delivery tracking.

\- Personalized food recommendations.

\- Improved preference memory.



\## 11. Project Objective



The primary objective of Twiggy Genie is to make food ordering accessible through AI assistants by providing a standardized MCP-based interface for restaurant discovery, menu exploration, cart management and order placement.



\---



\*\*Project: Twiggy Genie\*\*  

\*\*Concept: Order Food from Any AI Assistant, over MCP\*\*

