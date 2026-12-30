## MODIFIED Requirements

### Requirement: Personal memory

Hindsight SHALL retain, semantically recall and reflect on a dedicated personal bank using CPU-local BGE-M3 embeddings and local reranking. It SHALL use Hindsight 1.4.1 native `chatgpt` for every LLM stage, produce English output and keep new LLM tracing disabled.

#### Scenario: Stage selection

- **WHEN** synthetic facts are retained, consolidated and queried through Reflect
- **THEN** the default and Retain use `gpt-6-luna` at low reasoning effort
- **AND** consolidation uses `gpt-6.2-sol` at medium effort and Reflect uses `gpt-6.3-astra` at medium effort
- **AND** generated output is in English and no new LLM traces are emitted

#### Scenario: Concurrent operations

- **WHEN** simultaneous demand exceeds capacity
- **THEN** at most 5 LLM calls run globally, with at most 1 for Retain, 4 for consolidation and 2 for Reflect

#### Scenario: Time limits

- **WHEN** a provider stalls or Reflect makes multiple calls
- **THEN** the configured LLM request timeout is 300 seconds and Reflect has a 600-second wall-clock budget across calls

#### Scenario: Extraction error

- **WHEN** fact extraction fails during Retain
- **THEN** the operation reports failure instead of silently accepting incomplete extraction

#### Scenario: Persistent memory

- **WHEN** authenticated Hermes retains a unique fact, processing completes and both API and database restart
- **THEN** paraphrased recall finds the fact and reflection answers from it without an import or profile change

#### Scenario: Processing failure

- **WHEN** the database, model or provider prevents completion
- **THEN** the operation reports failure or visible pending work without false success, remote embedding fallback or loss of committed facts
