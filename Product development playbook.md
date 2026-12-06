### Problem validation

- Booking sites such as booking.com or globinn.in such sites use traditional method of booking a room, meaning they lack the understanding or coming up with an alternative solution.
- Even those sites don't have service to book halls for meeting or such corporate occasions.
- User has to manually look for alternatives or working staff of the organization has to look and recommned the alternatives.
- This is time consuming for both the user as well as the organization

### Defined target users:

- Corporate organization who are in need of meeting or seminar rooms

### Product objectives:

- To build a platform which eases the user work by means of using agentic system.

### Defined MVP:

- A platform that where user can select rooms, look for resources, choose them and during processing we use API endpoints to clarify with user's need such as importance of the resource or is the specific need negligable or not and by which we provide a backend process analyzing the DB to inform the user whether their need can be satisfied or not.

### Versions of the product:
- Primary MVP to check it on the market and gather customer feedback.
- Then the next step would be adding an agentic system which analyzes the user's request and the DB as well and come up with suggestions and alternatives to cut the API calls.
- Providing with the connection of calendar listing which rooms are available on which dates during which hours.
- Enabling a custom chat end-point for users just to check and book rooms in natural language text format and re-directing them to the site for verification and payment gateway.

### Competitors:
- https://www.corpvenue.com/
- https://www.hire4event.com/book-venue-for-corporate-event-and-conference/conference-hall
- https://spaceboat.in/seminar-room-for-rent/

### Tech stack:

- Python and FastAPI for backend
- React and typescript for frontend
- Swagger for API documentation
- Ollama for local hosting or external AI API such as Claude or if budgetary restrictions we can move with Openrouter or NVIDIA's API
- Github for CI/CD
- JWT for authentication
- Firebase for authentication
- Langchain or Google's ADK for Agentic workflow
- Styling Tailwind CSS
- Database PostgreSQL or MySQL
- Deployment either both frontend and backend in Render or frontend Render and backend in Railways or in AWS with S3 bucket
- Testing Playwright
- Grafana for observability of the platform
- Langfuse for LLM observability
- Chat interface we can use Telegram Bot or Whatsapp

### Existing vs our product

- The key distinction we are focusing is to make a chat first booking platform which eases the work of the user, while the existing products demands the user to scroll and choose the rooms and the necessities.
- The user can just text to the chat (agent), the agent analyzes it, processes in the backend and comes back with suggestions, users can select or re-demand and then it re-directs to the sire for verification and payment.

If product goes well we can develop a MCP server for the product