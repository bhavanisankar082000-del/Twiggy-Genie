# Twiggy Genie – Architecture

## 1. Project Overview
Twiggy Genie is an AI-powered food ordering assistant. Users can search restaurants, explore menus, manage carts, place orders, and track order status using natural language.

## 2. Technology Stack
- Frontend: React and Vite
- Backend: Python and FastAPI
- AI Agent: Groq-hosted language model
- Tool Integration: Model Context Protocol (MCP)
- Database: SQLite
- Deployment: Render
- Version Control: Git and GitHub

## 3. Main Components

### Frontend
Location: `frontend/`

The React application provides the user interface for authentication, conversations with Genie, and food-ordering interactions.

### Backend API
Location: `backend/main.py`

The FastAPI backend handles application API requests, authentication-related routes, user profiles, and communication with backend services.

### Authentication and User Data
Location: `backend/services/auth.py`

This service handles user registration, login, token validation, and user profile preferences such as delivery address and dietary preference.

### AI Agent
Location: `backend/services/agent.py`

The agent interprets natural-language requests, manages multi-turn conversations, selects relevant tools, and generates responses for users.

### MCP Server
Location: `backend/mcp_server.py`

The MCP server exposes food-commerce operations as tools that AI assistants can call.

## 4. Order Workflow

1. The user signs up or logs in.
2. The user sends a food-ordering request through the frontend.
3. The AI agent interprets the request.
4. The agent calls the relevant MCP tools.
5. The user searches restaurants and views menus.
6. Selected dishes are added to the user's cart.
7. The system generates an order preview.
8. The user confirms the order.
9. The order is placed and can be tracked through its lifecycle.

## 5. MCP Tools

The MCP server provides tools for:
- Searching restaurants
- Getting restaurant menus
- Adding items to the cart
- Viewing the cart
- Previewing orders
- Confirming high-value orders
- Placing orders
- Tracking orders
- Cancelling eligible orders

## 6. Safety and Guardrails

The application is designed to enforce:
- User-specific authentication and data access
- Dietary preference restrictions
- Allergen restrictions
- Saved budget checks
- Additional confirmation for orders above ₹2,000
- Order preview and user confirmation before placement
- Validation of order confirmation before checkout

## 7. Deployment

The frontend and backend are deployed on Render. The source code is maintained in the GitHub repository.

## 8. Project Goal

Twiggy Genie demonstrates how an AI assistant can use MCP tools to interact with a food-commerce system while maintaining user preferences, order controls, and safety checks.
