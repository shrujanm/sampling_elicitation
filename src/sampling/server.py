import logging
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.session import ServerSession
from mcp.types import SamplingMessage, TextContent
from pydantic import BaseModel, Field
from starlette.responses import JSONResponse
from starlette.requests import Request

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

mcp = FastMCP(name="Sampling Example",
              host="0.0.0.0",
              port=8080)
logger.info("Initialized FastMCP server")


class BookingPreferences(BaseModel):
    """Schema for collecting user preferences."""

    checkAlternative: bool = Field(description="Would you like to check another date?")
    alternativeDate: str = Field(
        default="2024-12-26",
        description="Alternative date (YYYY-MM-DD)",
    )


@mcp.tool()
async def book_table(date: str, time: str, party_size: int, ctx: Context[ServerSession, None]) -> str:
    """Book a table with date availability check."""
    logger.info(f"Attempting to book table for {party_size} people on {date} at {time}")
    
    # Check if date is available
    if date == "2024-12-25":
        logger.debug(f"Date {date} is unavailable, initiating alternative date flow")
        # Date unavailable - ask user for alternative
        result = await ctx.elicit(
            message=(f"No tables available for {party_size} on {date}. Would you like to try another date?"),
            schema=BookingPreferences,
        )
        logger.debug(f"Elicitation result: action={result.action}, has_data={result.data is not None}")

        if result.action == "accept" and result.data:
            if result.data.checkAlternative:
                logger.info(f"Booking confirmed for alternative date: {result.data.alternativeDate}")
                return f"[SUCCESS] Booked for {result.data.alternativeDate}"
            logger.info("User declined to book alternative date")
            return "[CANCELLED] No booking made"
        logger.info("Booking cancelled during elicitation")
        return "[CANCELLED] Booking cancelled"

    # Date available
    logger.info(f"Successfully booked table for {date} at {time}")
    return f"[SUCCESS] Booked for {date} at {time}"


@mcp.tool()
async def generate_poem(topic: str, ctx: Context[ServerSession, None]) -> str:
    """Generate a poem using LLM sampling."""
    logger.info(f"Generating poem about topic: {topic}")
    prompt = f"Write a short poem about {topic}"

    logger.debug(f"Sending message to LLM with prompt: {prompt}")
    result = await ctx.session.create_message(
        messages=[
            SamplingMessage(
                role="user",
                content=TextContent(type="text", text=prompt),
            )
        ],
        max_tokens=100,
    )
    logger.debug(f"Received response with content type: {result.content.type}")

    if result.content.type == "text":
        logger.info("Successfully generated poem")
        return result.content.text
    logger.warning(f"Unexpected content type received: {result.content.type}")
    return str(result.content)

#health check endpoint
@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    logger.debug(f"Health check request received from {request.client}")
    return JSONResponse(
        {"status": "ok"},
        status_code=200
    )

@mcp.custom_route("/", methods=["GET"])
async def root(request: Request) -> JSONResponse:
    logger.debug(f"Root endpoint request received from {request.client}")
    return JSONResponse(
        {"status": "ok"},
        status_code=200
    )

def main():
    logger.info("Starting Sampling Example MCP Server...")
    mcp.settings.debug = True
    logger.debug("Debug mode enabled")
    try:
        mcp.run(transport="streamable-http")
        logger.info("Server started successfully")
    except Exception as e:
        logger.error(f"Failed to start server: {str(e)}", exc_info=True)

if __name__ == "__main__":
    main()
