---
name: interview
argument-hint: [instructions]
description: Interview user in-depth to create a detailed spec
allowed-tools: AskUserQuestion, Write
---

Follow the user instructions and interview me in detail using the AskUserQuestionTool about literally anything: technical implementation, UI & UX, concerns, tradeoffs, etc. but make sure the questions are not obvious. be very in-depth and continue interviewing me continually until it's complete. then, write the spec to a file. <instructions>$ARGUMENTS</instructions>

If the user provides ambiguous answers, asks the model for a recommendation, or has follow-up questions with additional clarifications, then do any necessary research implied by the question, and come back to the user either different questions, or different phrasings of the previous questions to prepend any additional context that is helpful for the user to make a decision
