# Do You Read Me?

*Do You Read Me?* is a small Django-based observation lab exploring how websites communicate with AI crawlers, retrieval bots and other automated systems through machine-readable resources.

The project focuses on a simple question:

> If a website deliberately publishes information for machines, who actually requests it?

The experiment is practice-based rather than a controlled scientific study. Its aim is to make observable behaviour visible and to distinguish technical evidence from assumptions about how AI systems discover and use web content.

## What is being explored

The project publishes and observes several machine-readable resources, including:

- `robots.txt`
- `llms.txt`
- `/.well-known/ai.txt`
- `/.well-known/security.txt`
- Schema.org / JSON-LD
- XML sitemap (at `/sitemap.xml`)

The experiment distinguishes between different types of automated access where possible, such as:

- search engine crawlers
- AI training crawlers
- dataset or indexing crawlers
- user-triggered AI retrieval bots
- search engines using AI systems
- browser or agent tools visiting pages on request

A request from a crawler does not prove that content was used for training or included in an AI response. Likewise, the absence of a visible request does not prove that information was never obtained through another route.

## Observation approach

The production environment will use web server access logs as the primary source of observations.

Relevant signals may include:

- timestamp
- requested URL
- request method
- HTTP status
- user-agent
- IP address
- referrer
- request frequency and sequence

Bot identification is probabilistic rather than certain. User-agents can be spoofed, and IP information or behaviour patterns may be needed to strengthen an identification.

The project will therefore distinguish, where useful, between categories such as identified bots, suspected bots, human-like traffic and unknown traffic.

## Privacy

The experiment is designed to avoid collecting more information about ordinary website visitors than necessary.

Raw server logs may temporarily contain full IP addresses so that automated traffic can be classified and investigated. The intended retention period for raw logs is no more than 14 days.

Human-like traffic will subsequently be anonymised or removed from the research dataset. Technical data relating to identified or suspected automated traffic may be retained longer where this is relevant to the experiment.

Privacy and logging behaviour will be reviewed again before public deployment.

## Technical setup

The project currently uses:

- Python
- Django
- HTML
- CSS
- JavaScript
- Git / GitHub

The website is intentionally small. Crawler analysis is currently a local Python component, separate from the Django views.

The current architecture is approximately:

```
VPS / Nginx logs
        ↓
read-only SSH
        ↓
local Python analysis
        ↓
later processed findings / visualisation
```

A database will only be introduced if the experiment shows that persistent structured observations are actually needed.

## Local crawler analysis

The analysis runs locally, not as a public dashboard. It connects read-only to the VPS via SSH, reads Nginx access logs, and classifies observed requests by User-Agent. Where official provider information allows it, the analysis also performs IP-address verification against official provider network information.

The current provider set is:

- OpenAI
- Anthropic
- Perplexity
- Google
- Microsoft
- Mistral

A User-Agent match alone is not proof of provider identity. Where officially supported, the source IP is checked against official provider-published network information. Where a provider uses an official DNS verification method instead of fixed IP ranges, that method may be used. This IP/network verification is what the project refers to as `network verification`; otherwise the result remains unavailable. `Google-Extended` is a `robots.txt` policy choice, not an HTTP crawler or User-Agent, so it is not expected in access logs. `Googlebot` must not be interpreted as a direct Gemini request, and `bingbot` must not be interpreted as a direct Copilot request.

The analysis is experimental and still being developed. The planned first formal observation period is approximately two weeks. Raw server logs are not intended for direct publication; later public findings should use aggregated or otherwise processed data.

## Development status

The project is currently in the development and pre-deployment phase.

Already implemented:

- Django project structure
- experiment pages
- machine-readable resource pages
- root-level and `.well-known` resources
- Schema.org structured data
- sitemap support
- responsive navigation
- basic security review
- deployment notes

Monitoring, classification and findings visualisation will be added incrementally after deployment and initial log collection.

## Security

The project has undergone basic local security checks using:

- Bandit
- `pip-audit`
- Django's `manage.py check --deploy`

At the current development stage, known warnings relate primarily to production configuration such as `DEBUG`, HTTPS settings, secure cookies and the development `SECRET_KEY`.

These are documented separately in `deployment_notes.md` and must be resolved before production deployment.

Secrets and credentials must not be committed to the repository.

## AI-assisted development

This project was developed with assistance from ChatGPT and OpenAI Codex for technical discussion, code suggestions, review and documentation.

The development process remained human-led and human-in-the-loop. Architectural decisions, implementation choices and experimental design were made by the project owner, and generated code and recommendations were reviewed and tested before being accepted.

AI output is treated as input to the development process, not as an authority.

## Project philosophy

The project deliberately stays small and observable.

The priority is not to build an elaborate crawler-detection platform, but to first establish:

1. clear machine-readable resources;
2. reliable server-side logging;
3. reproducible observations;
4. cautious classification;
5. simple analysis and visualisation.

More complex infrastructure will only be added when the observations justify it.

## Deployment

Production-specific configuration and checks are maintained in:

```
deployment_notes.md
```

The deployment process will include validation of:

- HTTPS
- canonical production URLs
- machine-readable resources
- sitemap output
- structured data
- Django production settings
- Nginx logging
- privacy and log retention
