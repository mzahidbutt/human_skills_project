---
name: notes-generator
description: Generate comprehensive educational articles and learning materials about technical topics. Use when the user asks to "generate notes about [topic]", "create educational article about [topic]", "explain [topic] for professionals/beginners", "write learning material", or "create study notes". Supports technical and non-technical audiences with structured, well-researched content based on authoritative sources.
---

# Notes Generator

## Overview

This skill helps generate high-quality educational articles and learning materials about technical topics. It creates structured, accessible content suitable for both technical and non-technical audiences by researching official documentation and organizing information into clear, comprehensive notes.

## Workflow

When asked to generate notes or educational content:

### 1. Understand the Request

Identify:
- **Topic**: What subject to cover (e.g., cloud-native, Kubernetes, microservices)
- **Audience level**: Beginner, intermediate, or advanced
- **Article type**: Explainer, comparison, how-to guide, or general educational

If unclear, ask the user to clarify the target audience and specific focus areas.

### 2. Research Authoritative Sources

Before writing, search for official documentation and authoritative sources:

- Use WebSearch to find official documentation, authoritative blogs, and trusted sources
- Prioritize official project sites, foundation documentation (CNCF, Apache, etc.), and vendor docs
- See [authoritative-sources.md](references/authoritative-sources.md) for common trusted sources by topic area
- Gather key concepts, definitions, and use cases from multiple sources

### 3. Select Article Structure

Choose the appropriate template from [article-templates.md](references/article-templates.md):

- **Explainer Article**: For "What is X?" questions - covers definition, importance, key concepts, and use cases
- **Comparison Article**: For "X vs Y" questions - compares technologies, approaches, or solutions
- **How-To Guide**: For practical implementation - step-by-step instructions with examples
- **Conceptual Overview**: For understanding complex topics - breaks down architecture and components

### 4. Write the Article

Follow the writing guidelines in [writing-guidelines.md](references/writing-guidelines.md):

- Start with a clear definition or introduction
- Use progressive disclosure - simple to complex
- Include real-world examples and use cases
- Explain "why" before "how"
- Make it accessible to the target audience
- Use headings, bullet points, and formatting for readability

### 5. Include Sources

Always conclude with a "Sources" or "References" section:
- List all authoritative sources consulted
- Provide links to official documentation
- Credit organizations and projects appropriately

## Article Types Supported

### Educational Explainer
Explains what a technology or concept is, why it matters, and how it works. Best for foundational understanding.

### Comparison Article
Compares two or more technologies, approaches, or solutions. Helps users understand trade-offs and make decisions.

### How-To Guide
Provides step-by-step instructions for implementing or using a technology. Practical and action-oriented.

### Conceptual Overview
Breaks down complex systems into understandable components. Good for architecture and design patterns.

## Resources

### references/article-templates.md
Templates and structural patterns for different article types. Use these to ensure consistent, well-organized content.

### references/authoritative-sources.md
Curated list of trusted documentation sources organized by technology domain. Use for quick reference when researching topics.

### references/writing-guidelines.md
Best practices for educational writing including tone, clarity, examples, and accessibility. Follow these to create high-quality content.
