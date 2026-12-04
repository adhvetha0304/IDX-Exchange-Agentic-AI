# Project Reflection

One of the most interesting parts of this project was working with actual real estate data and building different agents that could work together. I got to apply a lot of what I have learned about databases and machine learning while also exploring concepts like semantic search, RAG and multi-agent orchestration.

One of the biggest challenges I faced was generating embeddings for around 39,000 active property listings because of the API limits. After exploring different options, I used a local embedding model along with SQLite and FAISS. This allowed me to index the entire active listing dataset without having to rely on external API calls for each listing.

I also encountered duplicate MLS identifiers while working with the database. I resolved this by using unique internal IDs while retaining the original MLS identifiers.

Another thing I learned was that getting individual agents to work is very different from getting them to work together. I spent a considerable amount of time testing conversation memory, follow-up queries and how information was passed between agents.

I also wanted to make sure the system was secure, which is why I kept database credentials outside the Docker sandbox and implemented an approval process for email drafts.

I also implemented local RAG using the real estate reference documents and a local language model. Running the model directly worked, but setting up a serving interface was more challenging because of memory limitations on my Mac. Using MLX helped establish a local inference connection with OpenClaw. There is still room for improvement, particularly in retrieval speed and live communication integrations.

Overall, I enjoyed working on this project because it gave me an opportunity to apply my technical knowledge to an actual industry use case and learn several new tools along the way.

## WhatsApp Integration

Connecting WhatsApp to the existing assistant required a custom OpenClaw plugin and an authenticated local HTTP bridge. The live tests verified property response formatting, market summaries, knowledge responses and session reset using synthetic data. Connecting the live channel to authorized MLS-backed workflows remains a future improvement.
