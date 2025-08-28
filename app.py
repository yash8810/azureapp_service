import os
from aiohttp import web
from aiohttp_middlewares import cors_middleware
from botbuilder.core import BotFrameworkAdapter, BotFrameworkAdapterSettings, TurnContext
from botbuilder.schema import Activity, ActivityTypes
from dotenv import load_dotenv
load_dotenv()
# === Configure environment variables ===
APP_ID = os.environ.get("MicrosoftAppId")
APP_PASSWORD = os.environ.get("MicrosoftAppPassword")


print(f"[INFO] Using MicrosoftAppId: {APP_ID}")
print(f"[INFO] Using MicrosoftAppPassword: {'*' * len(APP_PASSWORD)}")  # hide password

# === Setup Adapter (used in Azure / Emulator) ===
adapter_settings = BotFrameworkAdapterSettings(APP_ID, APP_PASSWORD)
adapter = BotFrameworkAdapter(adapter_settings)

# === Bot logic ===
async def handle_message(turn_context: TurnContext):
    if turn_context.activity.type == ActivityTypes.message:
        try:
            text = turn_context.activity.text.strip()
            parts = text.split()

            if len(parts) == 3:
                num1, num2, op = parts[0], parts[1], parts[2].lower()

                if num1.isdigit() and num2.isdigit():
                    num1, num2 = int(num1), int(num2)

                    if op == "add":
                        result = num1 + num2
                    elif op == "subtract":
                        result = num1 - num2
                    elif op == "multiply":
                        result = num1 * num2
                    elif op == "divide":
                        result = num1 / num2 if num2 != 0 else "Error: Division by zero"
                    else:
                        result = "Unknown operation! Use add, subtract, multiply, divide."

                    await turn_context.send_activity(f"Result: {result}")
                else:
                    await turn_context.send_activity("First two values must be integers.")
            else:
                await turn_context.send_activity(
                    "Please enter in format: `<num1> <num2> <operation>`\n"
                    "Example: `5 7 add`"
                )
        except Exception as e:
            await turn_context.send_activity(f"Error: {str(e)}")
    else:
        await turn_context.send_activity(f"[{turn_context.activity.type} event detected]")

# === Messages Endpoint ===
async def messages(request: web.Request) -> web.Response:
    print("[INFO] Received request on /api/messages")
    try:
        body = await request.json()
        print(f"[INFO] Request body: {body}")
        activity = Activity().deserialize(body)
        auth_header = request.headers.get("Authorization", "")

        # Postman test mode (no auth header)
        if not auth_header:
            print("[INFO] No Authorization header found - assuming Postman test mode")
            text = activity.text if activity.text else ""
            try:
                parts = text.split()
                if len(parts) == 3:
                    num1, num2, op = parts[0], parts[1], parts[2].lower()
                    if num1.isdigit() and num2.isdigit():
                        num1, num2 = int(num1), int(num2)

                        if op == "add":
                            result = num1 + num2
                        elif op == "subtract":
                            result = num1 - num2
                        elif op == "multiply":
                            result = num1 * num2
                        elif op == "divide":
                            result = num1 / num2 if num2 != 0 else "Error: Division by zero"
                        else:
                            result = "Unknown operation! Use add, subtract, multiply, divide."

                        return web.json_response({"reply": f"Result: {result}"})
                    else:
                        return web.json_response({"reply": "First two values must be integers."})
                else:
                    return web.json_response({"reply": "Please enter in format: `<num1> <num2> <operation>`"})
            except Exception as e:
                print(f"[ERROR] Postman mode error: {str(e)}")
                return web.json_response({"reply": f"Error: {str(e)}"})

        # Bot Framework (Emulator/Azure)
        else:
            print(f"[INFO] Authorization header received")
            try:
                response = await adapter.process_activity(activity, auth_header, handle_message)
                if response:
                    print(f"[INFO] Bot response status: {response.status}")
                    return web.json_response(data=response.body, status=response.status)
                return web.Response(status=201)
            except Exception as e:
                print(f"[ERROR] adapter.process_activity failed: {str(e)}")
                return web.Response(status=500, text=f"Bot error: {str(e)}")

    except Exception as e:
        print(f"[ERROR] messages endpoint failed: {str(e)}")
        return web.Response(status=500, text=f"Internal server error: {str(e)}")

# === Handle OPTIONS Preflight ===
async def handle_options(request):
    print("[INFO] OPTIONS request received")
    return web.Response(status=200)

# === Setup Web App with CORS ===
app = web.Application(middlewares=[
    cors_middleware(
        origins=["*"],  # Replace "*" with your actual domains in production!
        allow_credentials=True,
        expose_headers="*",
        allow_headers="*",
        allow_methods=["GET", "POST", "OPTIONS"]
    )
])

# Add routes
app.router.add_post("/api/messages", messages)
app.router.add_options("/api/messages", handle_options)

# === Serve app.html at root ===
async def index(request):
    return web.FileResponse("app.html")

app.router.add_get("/", index)

# === Run App ===
if __name__ == "__main__":
    try:
        print("[INFO] Starting bot app on http://localhost:3978")
        web.run_app(app, host="localhost", port=3978)
    except Exception as e:
        print(f"[FATAL] Application failed to start: {str(e)}")
        raise


async def get_config(request):
    return web.json_response({
        "botSecret": os.getenv("BOT_SECRET")
    })

# register route
app.router.add_get("/config", get_config)