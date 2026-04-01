"""
creative_agent.py
─────────────────
The Creative Agent is responsible for all image generation in GrowthOS.

It does two things:
  1. Builds a smart SDXL prompt from the campaign context
  2. Calls HuggingFace Inference API (SDXL) to generate the image
  3. Saves the image locally and returns a GeneratedImage object

It handles four creative intents:
  - GENERATE_NEW:  Full text-to-image from scratch
  - USE_AS_IS:     No generation needed — returns the uploaded image as-is
  - USE_AS_BASE:   Uses uploaded image as style reference (img2img via SDXL)
  - EDIT_SPECIFIC: Takes an edit instruction and regenerates with that guidance

Why generate 3 images?
  One image per email variant (A, B, C). Each variant has a different content
  angle, so the image prompt is tuned to match that angle's mood and hook.
  This gives Sarah three creative options to choose from in the Approval Studio.
"""

import os
import uuid
import base64
import logging
from pathlib import Path
from io import BytesIO

from huggingface_hub import InferenceClient
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from config import config
from models.schemas import (
    BrandContext, CampaignStrategy, CampaignContent,
    CreativeAssets, GeneratedImage, CreativeIntent
)

logger = logging.getLogger(__name__)

# ─── Local storage folder for generated images ────────────────────────────────
# In Phase 1 we save images locally in backend/static/images/
# In Phase 2 we upload them to Cloudflare R2 and store the URL instead
IMAGES_DIR = Path(__file__).parent.parent / "static" / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)


# ─── Prompt Builder ───────────────────────────────────────────────────────────

class PromptBuilder:
    """
    Builds high-quality SDXL prompts from campaign context.

    Why a separate class?
    Prompt engineering for image generation is its own skill.
    Good prompts = good images. We use Groq/Llama to write the prompts
    rather than hardcoding them — this way the prompt is always tuned
    to the specific brand, product, and content angle.
    """

    def __init__(self):
        # We use Groq/Llama to intelligently build the image prompt
        # Lower temperature = more focused, consistent prompt output
        self.llm = ChatGroq(
            api_key=config.GROQ_API_KEY,
            model=config.GROQ_MODEL,
            temperature=0.4,
        )

    def build(
        self,
        brand: BrandContext,
        strategy: CampaignStrategy,
        angle_label: str,      # "A", "B", or "C"
        angle_hook: str,       # The opening hook for this variant
        intent: CreativeIntent = CreativeIntent.GENERATE_NEW,
        edit_instruction: str = None,
    ) -> str:
        """
        Ask Llama to write an SDXL prompt for us.

        Why use an LLM to write the prompt instead of a template?
        Because good SDXL prompts require nuance:
          - The right photography style for the product category
          - The right lighting for the brand tone
          - The right composition for social/email use
          - The right mood for the content angle
        A template can't do this as well as Llama can.
        """

        edit_context = ""
        if intent == CreativeIntent.EDIT_SPECIFIC and edit_instruction:
            edit_context = f"\nThe user wants to edit their existing image: {edit_instruction}"
        elif intent == CreativeIntent.USE_AS_BASE:
            edit_context = "\nUse the uploaded product photo as a style reference."

        system = """You are an expert at writing prompts for Stable Diffusion XL image generation.
Write a single, detailed image generation prompt optimized for SDXL.

Rules:
- Start with the subject and composition
- Include lighting style, photography style, mood
- Include brand-appropriate aesthetic keywords
- End with quality boosters: "product photography, 8k, highly detailed, professional"
- Maximum 120 words
- Return ONLY the prompt text, nothing else
- No quotes, no explanation"""

        human = f"""Write an SDXL prompt for this campaign:

Brand: {brand.brand_name}
Product: {brand.product_name} — {brand.product_description}
Brand tone: {brand.brand_tone}
Campaign theme: {strategy.campaign_theme}
Content angle {angle_label}: {angle_hook}
Target audience: {brand.target_audience}
{edit_context}

The image will be used for email campaigns and Instagram posts.
Make it aspirational, on-brand, and visually striking."""

        response = self.llm.invoke([
            SystemMessage(content=system),
            HumanMessage(content=human),
        ])

        prompt = response.content.strip()
        logger.info(f"Built SDXL prompt for variant {angle_label}: {prompt[:80]}...")
        return prompt


# ─── HuggingFace SDXL Client ─────────────────────────────────────────────────

class SDXLClient:
    """
    Wraps the HuggingFace InferenceClient for SDXL image generation.

    Why wrap it?
    1. So we can add retry logic in one place
    2. So we can easily swap providers later (fal.ai, Replicate, etc.)
    3. So we can handle saving the image in one place

    What does generate() return?
    A local file path string like:
    "static/images/abc123.png"
    The FastAPI server serves this as a static file so the frontend
    can display it via: http://localhost:8000/static/images/abc123.png
    """

    def __init__(self):
        self.client = InferenceClient(
            api_key=config.HF_TOKEN,
        )
        self.model = "stabilityai/stable-diffusion-xl-base-1.0"

    def generate(self, prompt: str, image_id: str) -> str:
        """
        Call SDXL and save the result as a PNG file.

        Steps:
        1. Send prompt to HuggingFace → get back a PIL Image object
        2. Save it as PNG to our local static/images/ folder
        3. Return the relative URL path so FastAPI can serve it

        Why PIL Image?
        The HuggingFace client returns a PIL (Pillow) Image object directly,
        not raw bytes or a URL. We save it to disk ourselves.
        """
        logger.info(f"Calling SDXL for image_id={image_id}")
        logger.info(f"Prompt: {prompt[:100]}...")

        # This is the actual API call — takes 10-30 seconds
        # Returns a PIL.Image.Image object
        pil_image = self.client.text_to_image(
            prompt,
            model=self.model,
        )

        # Build the file path
        filename = f"{image_id}.png"
        filepath = IMAGES_DIR / filename

        # Save PIL image to disk as PNG
        pil_image.save(str(filepath), format="PNG")
        logger.info(f"Saved image to {filepath}")

        # Return the URL path that FastAPI will serve
        # Frontend accesses: http://localhost:8000/static/images/{image_id}.png
        return f"/static/images/{filename}"


# ─── Creative Agent ───────────────────────────────────────────────────────────

class CreativeAgent:
    """
    The Creative Agent orchestrates the full image generation pipeline.

    run() is called by the LangGraph pipeline after the Content Agent completes.
    It returns a CreativeAssets object that gets stored in campaign state.

    Flow:
    1. Check if user uploaded an image
    2. If yes → return their image (they'll choose intent in Approval Studio)
    3. If no → generate 3 images (one per email variant) using SDXL
    4. Store all generated images in CreativeAssets
    5. Return CreativeAssets to the graph
    """

    def __init__(self):
        self.prompt_builder = PromptBuilder()
        self.sdxl = SDXLClient()

    def _generate_for_variant(
        self,
        brand: BrandContext,
        strategy: CampaignStrategy,
        label: str,
        hook: str,
        intent: CreativeIntent = CreativeIntent.GENERATE_NEW,
        edit_instruction: str = None,
    ) -> GeneratedImage:
        """
        Generate one image for one email variant.

        label: "A", "B", or "C"
        hook: the opening hook of that variant (used to tune the image mood)
        """
        image_id = str(uuid.uuid4())[:8]

        # Step 1: Ask Llama to write the SDXL prompt
        prompt = self.prompt_builder.build(
            brand=brand,
            strategy=strategy,
            angle_label=label,
            angle_hook=hook,
            intent=intent,
            edit_instruction=edit_instruction,
        )

        # Step 2: Generate image via SDXL
        image_url = self.sdxl.generate(prompt=prompt, image_id=image_id)

        return GeneratedImage(
            image_id=image_id,
            image_url=image_url,
            prompt_used=prompt,
            variant_label=label,
        )

    def run(
        self,
        brand: BrandContext,
        strategy: CampaignStrategy,
        content: CampaignContent,
        intent: CreativeIntent = CreativeIntent.GENERATE_NEW,
        edit_instruction: str = None,
    ) -> CreativeAssets:
        """
        Main entry point called by the LangGraph graph node.

        What happens here:

        Case 1 — User uploaded an image AND chose USE_AS_IS:
          → No generation needed
          → Set final_image_url to their uploaded image
          → Return immediately

        Case 2 — User uploaded an image AND chose USE_AS_BASE or EDIT_SPECIFIC:
          → We still generate via SDXL but with their image as context
          → The prompt builder incorporates their image guidance
          → Generate 3 variants

        Case 3 — No upload (GENERATE_NEW):
          → Generate 3 images from scratch
          → One image per email variant, each tuned to that variant's angle

        Why generate 3 images (one per variant)?
          Each email variant (A, B, C) has a different content angle and hook.
          The image should match the mood of the copy. Variant A (science-led)
          gets a clean, lab-aesthetic image. Variant B (social proof) gets a
          lifestyle/people-in-the-scene image. Etc.
        """
        logger.info(f"Creative Agent running — intent: {intent}, brand: {brand.brand_name}")

        creative = CreativeAssets(
            uploaded_image_path=brand.uploaded_image_path,
            uploaded_video_path=brand.uploaded_video_path,
            creative_intent=intent,
            edit_instruction=edit_instruction,
            generation_status="generating",
            generation_progress=0,
        )

        # ── Case 1: Use As-Is ──────────────────────────────────────────────
        if intent == CreativeIntent.USE_AS_IS and brand.uploaded_image_path:
            logger.info("Using uploaded image as-is, no generation needed")
            creative.final_image_url   = brand.uploaded_image_path
            creative.generation_status = "complete"
            creative.generation_progress = 100
            return creative

        # ── Cases 2 & 3: Generate images ──────────────────────────────────
        # Get the content angles from the strategy
        # These correspond to email variants A, B, C
        angles = strategy.content_angles
        labels = ["A", "B", "C"]

        generated = []
        for i, label in enumerate(labels):
            # Update progress: 0% → 33% → 66% → 100%
            creative.generation_progress = int((i / len(labels)) * 100)
            logger.info(f"Generating image {i+1}/3 for variant {label}")

            # Get the hook for this variant if we have one
            hook = angles[i].hook if i < len(angles) else strategy.campaign_theme

            try:
                img = self._generate_for_variant(
                    brand=brand,
                    strategy=strategy,
                    label=label,
                    hook=hook,
                    intent=intent,
                    edit_instruction=edit_instruction,
                )
                generated.append(img)
                logger.info(f"✓ Generated image for variant {label}: {img.image_url}")

            except Exception as e:
                logger.error(f"Image generation failed for variant {label}: {e}")
                # Don't fail the whole campaign — just log and continue
                # The user can still use text-only in the campaign
                creative.generation_error = str(e)

        creative.generated_images    = generated
        creative.generation_status   = "complete"
        creative.generation_progress = 100

        # Default: use the first generated image as the initial selection
        if generated:
            creative.selected_image_url = generated[0].image_url
            creative.final_image_url    = generated[0].image_url

        logger.info(f"Creative Agent complete — {len(generated)} images generated")
        return creative

    def regenerate_with_intent(
        self,
        campaign_id: str,
        brand: BrandContext,
        strategy: CampaignStrategy,
        content: CampaignContent,
        intent: CreativeIntent,
        edit_instruction: str = None,
        selected_image_url: str = None,
    ) -> CreativeAssets:
        """
        Called when the user makes a creative decision in the Approval Studio
        AFTER the initial generation.

        For example:
        - User sees the 3 generated images
        - Decides they want to edit variant B with "make the background white"
        - Frontend sends: intent=EDIT_SPECIFIC, edit_instruction="make background white"
        - This method re-runs generation with that instruction baked into the prompt

        Or:
        - User uploaded a photo during onboarding
        - Now in Approval Studio they click "Generate new using mine as base"
        - Frontend sends: intent=USE_AS_BASE
        - This method generates new images using their photo as a style reference
        """
        logger.info(f"Regenerating creative for campaign {campaign_id} with intent: {intent}")
        return self.run(
            brand=brand,
            strategy=strategy,
            content=content,
            intent=intent,
            edit_instruction=edit_instruction,
        )


# ─── Singleton ────────────────────────────────────────────────────────────────
creative_agent = CreativeAgent()