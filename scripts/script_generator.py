"""
Template-based script generator - API шаардлагагүй
Fallback when Gemini API quota is exhausted
"""
import random
from datetime import datetime

SCRIPT_TEMPLATES = {
    "ai_facts": {
        "hooks": [
            "Did you know that AI can now {fact}? This changes everything.",
            "AI just did something nobody expected. {fact}.",
            "Wait... AI can actually {fact}? Here's what you need to know.",
            "This AI fact will blow your mind. {fact}.",
            "Nobody talks about this, but AI {fact}."
        ],
        "bodies": [
            "Scientists discovered that {detail}. This means {implication}.",
            "Researchers found out {detail}. The implications are huge.",
            "Here's what most people don't know: {detail}.",
            "Breaking news in AI: {detail}.",
            "The future is here. {detail}."
        ],
        "endings": [
            "Follow for more AI facts that will change how you see the world.",
            "This is just the beginning. Follow for daily AI updates.",
            "Want to know more? Follow for the latest AI discoveries.",
            "The AI revolution is happening now. Follow to stay updated.",
            "Don't miss what's coming next. Follow for more."
        ],
        "facts": [
            "write entire programs from just a description",
            "detect diseases faster than human doctors",
            "create art that sells for thousands of dollars",
            "predict weather patterns with 95% accuracy",
            "translate 100 languages in real-time",
            "drive cars better than most humans",
            "write music that makes people cry",
            "solve math problems that stumped scientists for decades"
        ],
        "details": [
            "new AI models can learn from just one example",
            "the latest AI can understand human emotions",
            "AI is now better at coding than 90% of programmers",
            "these systems can predict natural disasters days before",
            "AI-generated content is indistinguishable from human work"
        ],
        "implications": [
            "the world as we know it is changing fast",
            "we need to rethink how we work and learn",
            "the future of jobs will be completely different",
            "education needs to adapt to this new reality",
            "our relationship with technology will never be the same"
        ]
    },
    "tech_news": {
        "hooks": [
            "Breaking: {company} just announced something HUGE.",
            "This changes everything about {topic}.",
            "You need to hear this about {company}.",
            "Just in: {company} drops a game-changer.",
            "The tech world is going crazy about this."
        ],
        "bodies": [
            "{company} revealed {news}. This is bigger than most people realize.",
            "Here's what happened: {news}. The industry is shocked.",
            "Sources confirm {news}. This could change everything.",
            "Breaking development: {news}.",
            "This just dropped and it's massive: {news}."
        ],
        "endings": [
            "Follow for the latest tech news before everyone else.",
            "Stay updated - follow for daily tech breaking news.",
            "This story is developing. Follow for updates.",
            "Don't get left behind. Follow for tech news.",
            "More details coming soon. Follow to stay informed."
        ],
        "companies": ["Apple", "Google", "Microsoft", "Tesla", "SpaceX", "OpenAI", "Samsung", "Meta"],
        "topics": ["AI", "smartphones", "electric vehicles", "space travel", "quantum computing", "AR glasses"],
        "news_items": [
            "a new product that will dominate the market",
            "partnerships that could reshape the industry",
            "a breakthrough that nobody saw coming",
            "layoffs affecting thousands of workers",
            "a new feature that changes how we use technology",
            "record-breaking sales numbers"
        ]
    },
    "motivational": {
        "hooks": [
            "Watch this when you feel like giving up.",
            "The truth about {topic} that nobody tells you.",
            "This one mindset shift changed my entire life.",
            "If you're struggling right now, you need to hear this.",
            "The secret to {topic} is simpler than you think."
        ],
        "bodies": [
            "Most people think {myth}. But the truth is {truth}.",
            "Here's what successful people know: {truth}.",
            "The difference between winners and losers: {truth}.",
            "You've been told {myth}. Let me tell you the real story.",
            "This is the hardest lesson I ever learned: {truth}."
        ],
        "endings": [
            "Save this video. You'll need it someday.",
            "If this resonated, share it with someone who needs it.",
            "Your future self will thank you for watching this.",
            "Start today. Not tomorrow. Today.",
            "The only person who can change your life is you."
        ],
        "topics": ["success", "discipline", "motivation", "happiness", "growth", "resilience"],
        "myths": [
            "you need talent to succeed",
            "motivation comes before action",
            "success happens overnight",
            "you need to be perfect",
            "failure is the end"
        ],
        "truths": [
            "action creates motivation, not the other way around",
            "consistency beats perfection every single time",
            "every failure is just a lesson in disguise",
            "small daily improvements lead to massive results",
            "discipline is choosing between what you want now and what you want most"
        ]
    }
}


def generate_script(niche="ai_facts", duration=45):
    templates = SCRIPT_TEMPLATES.get(niche, SCRIPT_TEMPLATES["ai_facts"])

    hook = random.choice(templates["hooks"])
    body = random.choice(templates["bodies"])
    ending = random.choice(templates["endings"])

    replacements = {
        "{fact}": random.choice(templates.get("facts", ["exist in ways we never imagined"])),
        "{detail}": random.choice(templates.get("details", ["the technology is advancing rapidly"])),
        "{implication}": random.choice(templates.get("implications", ["everything is about to change"])),
        "{company}": random.choice(templates.get("companies", ["Tech Giant"])),
        "{topic}": random.choice(templates.get("topics", ["technology"])),
        "{news}": random.choice(templates.get("news_items", ["major breakthrough"])),
        "{myth}": random.choice(templates.get("myths", ["success is easy"])),
        "{truth}": random.choice(templates.get("truths", ["it takes daily effort"])),
    }

    for key, value in replacements.items():
        hook = hook.replace(key, value)
        body = body.replace(key, value)

    script = f"{hook}\n\n{body}\n\n{ending}"
    return script


def generate_title(niche="ai_facts"):
    titles = {
        "ai_facts": [
            "AI Fact That Will SHOCK You",
            "Did You Know This About AI?",
            "AI Is Changing EVERYTHING",
            "This AI Secret Will Blow Your Mind",
            "3 AI Facts Nobody Tells You"
        ],
        "tech_news": [
            "Breaking Tech News You Need to Know",
            "This Changes Everything in Tech",
            "Just In: Major Tech Update",
            "Tech News That SHOCKED Everyone",
            "The Future of Tech Is Here"
        ],
        "motivational": [
            "Watch This When You Feel Like Quitting",
            "The Truth Nobody Tells You",
            "This Will Change How You Think",
            "Your Mind Needs to Hear This",
            "The Secret to Never Giving Up"
        ]
    }
    return random.choice(titles.get(niche, titles["ai_facts"]))


if __name__ == "__main__":
    for niche in ["ai_facts", "tech_news", "motivational"]:
        print(f"\n{'='*50}")
        print(f"Niche: {niche}")
        print(f"Title: {generate_title(niche)}")
        print(f"Script:\n{generate_script(niche)}")
