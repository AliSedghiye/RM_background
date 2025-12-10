import logging
import os
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from PIL import Image
from remove import remove
import io
import concurrent.futures
from functools import partial

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot token - you'll need to set this as an environment variable
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

if not BOT_TOKEN:
    raise ValueError("Please set TELEGRAM_BOT_TOKEN environment variable")

# Ensure uploads directory exists
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "static", "uploads")
if os.path.exists(UPLOAD_FOLDER):
    if not os.path.isdir(UPLOAD_FOLDER):
        os.remove(UPLOAD_FOLDER)
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
else:
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    await update.message.reply_text(
        'Hi! Send me an image and I will remove the background for you!\n'
        'Just send any photo and I\'ll process it automatically.'
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /help is issued."""
    await update.message.reply_text(
        'How to use this bot:\n'
        '1. Send me any image\n'
        '2. I will remove the background\n'
        '3. You will receive the processed image back\n\n'
        'Supported formats: JPG, PNG, WebP'
    )

def process_image_sync(input_path):
    """Synchronous function to process image - runs in thread pool."""
    input_image = Image.open(input_path)

    # Resize very large images before processing to reduce timeout
    max_size = (2048, 2048)  # Maximum size for processing
    if input_image.size[0] > max_size[0] or input_image.size[1] > max_size[1]:
        # Keep aspect ratio while resizing
        input_image.thumbnail(max_size, Image.Resampling.LANCZOS)

    return remove(input_image)

async def process_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Process the uploaded photo and remove background."""
    processing_msg = None
    input_path = None

    try:
        # Send processing message
        processing_msg = await update.message.reply_text("🔄 Processing your image...")

        # Get the largest photo size
        photo = update.message.photo[-1]

        # Download the photo
        file = await context.bot.get_file(photo.file_id)

        # Create a unique filename
        filename = f"{photo.file_id}.jpg"
        input_path = os.path.join(UPLOAD_FOLDER, filename)

        # Download and save the file
        await file.download_to_drive(input_path)

        # Update progress message
        await processing_msg.edit_text("🤖 Removing background... This may take a moment.")

        # Process the image in a thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        with concurrent.futures.ThreadPoolExecutor() as executor:
            # Run the blocking operation in a thread with timeout
            try:
                output_image = await asyncio.wait_for(
                    loop.run_in_executor(executor, process_image_sync, input_path),
                    timeout=300.0  # 5 minute timeout for large images
                )
            except asyncio.TimeoutError:
                await processing_msg.edit_text(
                    "⏰ Processing is taking longer than expected. This might be due to a large image or server load. Please try with a smaller image or try again later."
                )
                return

        # Update progress message for sending
        await processing_msg.edit_text("📤 Sending your processed image...")

        # Create two buffers - one for photo, one for document
        output_buffer_photo = io.BytesIO()
        output_buffer_document = io.BytesIO()

        # Optimize image size for large images
        if output_image.size[0] * output_image.size[1] > 2000000:  # If image is very large
            # Resize for photo preview to reduce upload time
            photo_image = output_image.copy()
            photo_image.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
            photo_image.save(output_buffer_photo, format='PNG', optimize=True)
        else:
            output_image.save(output_buffer_photo, format='PNG')

        output_image.save(output_buffer_document, format='PNG')

        output_buffer_photo.seek(0)
        output_buffer_document.seek(0)

        # Send the processed image as photo (for preview) with timeout
        try:
            await asyncio.wait_for(
                update.message.reply_photo(
                    photo=output_buffer_photo,
                    caption="✅ Background removed! Here's your image with transparent background."
                ),
                timeout=60.0  # 1 minute timeout for sending
            )
        except asyncio.TimeoutError:
            await processing_msg.edit_text(
                "⚠️ Image processed successfully but upload is taking too long. Sending as document instead..."
            )
            # Skip photo and just send document
            output_buffer_photo = None

        # Send the processed image as PNG document (for download) with timeout
        output_filename = f"no_bg_{photo.file_id}.png"
        try:
            await asyncio.wait_for(
                update.message.reply_document(
                    document=output_buffer_document,
                    filename=output_filename,
                    caption="📁 Download the PNG file above"
                ),
                timeout=120.0  # 2 minute timeout for document upload
            )
        except asyncio.TimeoutError:
            await processing_msg.edit_text(
                "⚠️ Processing completed but file is too large to send. Please try with a smaller image."
            )
            return

        # Delete the processing message only after successful completion
        try:
            await processing_msg.delete()
        except:
            pass  # Message might already be deleted or expired

    except asyncio.TimeoutError:
        logger.error("Image processing timed out")
        if processing_msg:
            try:
                await processing_msg.edit_text(
                    "⏰ Processing timed out. Please try with a smaller image or try again later."
                )
            except:
                await update.message.reply_text(
                    "⏰ Processing timed out. Please try with a smaller image or try again later."
                )
    except Exception as e:
        logger.error(f"Error processing image: {e}")
        error_msg = "❌ Sorry, there was an error processing your image."

        if "timeout" in str(e).lower() or "timed out" in str(e).lower():
            error_msg += " The processing took too long. Please try with a smaller image."
        else:
            error_msg += " Please try again with a different image."

        if processing_msg:
            try:
                await processing_msg.edit_text(error_msg)
            except:
                # If we can't edit the processing message, send a new one
                await update.message.reply_text(error_msg)
        else:
            await update.message.reply_text(error_msg)
    finally:
        # Clean up files
        if input_path and os.path.exists(input_path):
            try:
                os.remove(input_path)
            except:
                pass

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle image files sent as documents."""
    document = update.message.document
    processing_msg = None
    input_path = None

    # Check if it's an image file
    if document.mime_type and document.mime_type.startswith('image/'):
        try:
            # Send processing message
            processing_msg = await update.message.reply_text("🔄 Processing your image...")

            # Download the document
            file = await context.bot.get_file(document.file_id)
            filename = document.file_name or f"{document.file_id}.jpg"
            input_path = os.path.join(UPLOAD_FOLDER, filename)

            # Download and save the file
            await file.download_to_drive(input_path)

            # Update progress message
            await processing_msg.edit_text("🤖 Removing background... This may take a moment.")

            # Process the image in a thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            with concurrent.futures.ThreadPoolExecutor() as executor:
                # Run the blocking operation in a thread with timeout
                try:
                    output_image = await asyncio.wait_for(
                        loop.run_in_executor(executor, process_image_sync, input_path),
                        timeout=300.0  # 5 minute timeout for large images
                    )
                except asyncio.TimeoutError:
                    await processing_msg.edit_text(
                        "⏰ Processing is taking longer than expected. This might be due to a large image or server load. Please try with a smaller image or try again later."
                    )
                    return

            # Update progress message for sending
            await processing_msg.edit_text("📤 Sending your processed image...")

            # Save processed image to bytes
            output_buffer = io.BytesIO()
            output_image.save(output_buffer, format='PNG', optimize=True)
            output_buffer.seek(0)

            # Send the processed image back with timeout
            try:
                await asyncio.wait_for(
                    update.message.reply_document(
                        document=output_buffer,
                        filename=f"no_bg_{filename.split('.')[0]}.png",
                        caption="✅ Background removed! Here's your image with transparent background."
                    ),
                    timeout=120.0  # 2 minute timeout for document upload
                )
            except asyncio.TimeoutError:
                await processing_msg.edit_text(
                    "⚠️ Processing completed but file is too large to send. Please try with a smaller image."
                )
                return

            # Delete the processing message only after successful completion
            try:
                await processing_msg.delete()
            except:
                pass  # Message might already be deleted or expired

        except asyncio.TimeoutError:
            logger.error("Document processing timed out")
            if processing_msg:
                try:
                    await processing_msg.edit_text(
                        "⏰ Processing timed out. Please try with a smaller image or try again later."
                    )
                except:
                    await update.message.reply_text(
                        "⏰ Processing timed out. Please try with a smaller image or try again later."
                    )
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            error_msg = "❌ Sorry, there was an error processing your image."

            if "timeout" in str(e).lower() or "timed out" in str(e).lower():
                error_msg += " The processing took too long. Please try with a smaller image."
            else:
                error_msg += " Please try again with a different image."

            if processing_msg:
                try:
                    await processing_msg.edit_text(error_msg)
                except:
                    await update.message.reply_text(error_msg)
            else:
                await update.message.reply_text(error_msg)
        finally:
            # Clean up files
            if input_path and os.path.exists(input_path):
                try:
                    os.remove(input_path)
                except:
                    pass
    else:
        await update.message.reply_text(
            "📷 Please send an image file. I can only process photos!"
        )

async def handle_other_messages(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle non-photo messages."""
    await update.message.reply_text(
        "📷 Please send me a photo to remove its background!\n"
        "You can send it as a photo or as a file."
    )

def main() -> None:
    """Start the bot."""
    # Create the Application
    application = Application.builder().token(BOT_TOKEN).build()

    # Add command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))

    # Add photo handler
    application.add_handler(MessageHandler(filters.PHOTO, process_photo))

    # Add document handler for image files
    application.add_handler(MessageHandler(filters.Document.ALL, handle_document))

    # Add handler for other messages
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_other_messages))

    # Run the bot until the user presses Ctrl-C
    print("🤖 Bot is starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()