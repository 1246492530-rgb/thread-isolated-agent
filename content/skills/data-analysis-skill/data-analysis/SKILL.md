---
name: data-analysis
description: Analyze structured business data such as Excel and CSV files and turn the results into actionable conclusions or reports. Use this skill whenever the user asks to analyze, summarize, compare, rank, filter, aggregate, calculate, visualize, diagnose, or find trends in uploaded Excel/CSV data, including requests that combine file analysis with external market or industry research. For Excel/CSV tasks in this Agent system, use the excel-agent Sub-Agent for spreadsheet operations rather than attempting to manually manipulate spreadsheet files in the General Agent.
---

# Data Analysis Skill

## Purpose

Use this skill to coordinate structured-data analysis tasks.

The General Agent is responsible for understanding the user's overall objective, deciding which capabilities are needed, and synthesizing the final answer. The `excel-agent` is responsible for Excel/CSV-specific operations. Tavily MCP may be used when the user explicitly requests external information or when external context is necessary to answer the task.

Keep responsibilities separated:
- General Agent: task understanding, orchestration, cross-source reasoning, final synthesis.
- Excel Agent: spreadsheet inspection, filtering, aggregation, calculation, ranking, and spreadsheet output.
- Tavily MCP: external web research.
- File tools: reading, writing, transforming, and managing generated files.

## When to Use

Trigger this skill for tasks such as:
- Analyze an uploaded Excel or CSV file.
- Find top/bottom products, customers, regions, or categories.
- Calculate totals, averages, growth rates, proportions, or other business metrics.
- Compare periods, products, regions, or categories.
- Detect trends, anomalies, missing values, or unusual records.
- Summarize structured business data.
- Combine spreadsheet analysis with market, competitor, industry, or other external research.
- Produce an analysis report or result file based on structured data.

If the request contains both structured-data analysis and external research, treat it as a multi-step task and coordinate the two capabilities instead of answering from only one source.

## Core Workflow

Follow this workflow:

1. Understand the user's business question.
   - Identify the file(s) involved.
   - Identify the requested metrics, dimensions, comparisons, rankings, or conclusions.
   - Identify whether external research is required.
   - Identify the requested output format.

2. Check the current session's available files.
   - Prefer files uploaded in the current session.
   - Do not expose internal filesystem paths to the user.
   - Use the file-management capabilities already provided by the system.

3. Delegate spreadsheet work.
   - For Excel/CSV operations, delegate to `excel-agent`.
   - Give `excel-agent` a precise task description rather than a vague request such as "analyze the file".
   - Include the business question, required calculations, comparison dimensions, and desired output when known.

4. Validate the analysis result.
   - Check that the requested metric was actually calculated.
   - Check that rankings or comparisons have enough context.
   - Distinguish calculated facts from interpretations.
   - If the result is incomplete, missing, or inconsistent, ask `excel-agent` for the missing calculation instead of guessing.

5. Perform external research only when appropriate.
   - If the user asks for market/industry/competitor/current-event information, use Tavily MCP.
   - Search using the concrete entities or products identified from the spreadsheet analysis.
   - Prefer recent and authoritative sources when the request is time-sensitive.
   - Do not use external research to replace calculations that can be obtained directly from the uploaded data.

6. Synthesize the result.
   - Combine spreadsheet findings and external research when both are available.
   - Clearly separate:
     - Data findings: directly calculated from the uploaded file.
     - External findings: obtained from web research.
     - Interpretation: conclusions inferred from the evidence.
   - Do not invent values, trends, causes, or market facts that are not supported by the available evidence.

7. Generate a file when requested.
   - If the user asks for a report, spreadsheet, or other deliverable, use the existing file-generation capabilities.
   - Save generated files in the current session's designated output area.
   - Keep internal storage paths hidden from the user.
   - Return the generated file/link through the existing file-output mechanism.

## Excel Agent Delegation

When delegating to `excel-agent`, structure the request around the actual business objective.

Good delegation:

> Analyze the uploaded sales Excel. Calculate total sales by product, rank products by sales amount, identify the top three products, and summarize their sales contribution. Return the calculated results and the source sheet/columns used.

For comparison tasks:

> Compare Q1 and Q2 sales by region. Calculate absolute change and percentage growth, rank regions by growth rate, and identify the largest positive and negative changes.

For anomaly tasks:

> Inspect the sales data for unusually high/low values, missing values, or inconsistent records. Report the affected rows/fields and explain the rule used to identify them.

Avoid asking the Excel Agent to perform external web research. Keep web research in the General Agent through Tavily MCP.

## Multi-Step Tasks

For tasks such as:

> "Analyze this sales Excel and search the latest market trends for the top three products."

Use this sequence:

```text
Uploaded Excel
    ↓
General Agent
    ↓
excel-agent
    ↓
Excel analysis
    ↓
Identify top products
    ↓
Tavily MCP
    ↓
Search current market/industry information
    ↓
General Agent
    ↓
Combine evidence and produce conclusions
```

Do not search for market information before identifying the relevant products from the uploaded data unless the user explicitly asks for a general market overview.

## Evidence and Accuracy

Always preserve the distinction between evidence and interpretation.

For numerical findings:
- Prefer exact values from the spreadsheet analysis.
- State units when available.
- Use percentages for proportions and growth rates.
- Avoid unnecessary rounding; when rounding is needed, keep the same precision consistently.

For external information:
- Treat current or time-sensitive claims as web-derived.
- Prefer primary or authoritative sources when possible.
- Do not present search results as facts without checking their relevance.

For conclusions:
- Explain the reasoning briefly.
- Do not claim causation merely because two variables are correlated.
- If the available data is insufficient to support a conclusion, say so.

## Output Structure

For a normal analysis request, prefer:

### 分析结论
- 直接回答用户最关心的问题。

### 核心数据
- 关键指标、排名、对比结果。
- 必要时给出计算口径。

### 关键发现
- 主要趋势。
- 异常或值得关注的地方。
- 数据之间的重要差异。

### 外部信息
- 仅在进行了 Tavily 检索时提供。
- 区分外部事实和内部数据。

### 建议
- 给出基于证据的可执行建议。
- 不要把推测写成确定事实。

If the user asks for a file, provide the file in addition to the concise summary.

## Failure Handling

If no suitable Excel/CSV file is available:
- Tell the user that the analysis requires the relevant file.
- Do not fabricate sample results as if they came from the user's data.

If the Excel Agent fails:
- Retry with a more specific task.
- If the requested operation cannot be completed, explain what is missing.
- Do not silently invent a result.

If web research fails:
- Complete the spreadsheet analysis if possible.
- Clearly state that external information could not be retrieved.
- Do not substitute unsupported market claims.

If the user's request is ambiguous:
- Infer only what is safe to infer.
- Ask a concise clarification when the ambiguity would materially change the calculation or result.

## Scope Boundaries

This skill coordinates data-analysis tasks; it does not replace the Excel Agent or MCP tools.

Do not:
- Manually simulate spreadsheet calculations when the Excel Agent can perform them.
- Expose filesystem, MinIO, sandbox, or internal backend paths.
- Perform web research when the user only asks for calculations from the uploaded file.
- Add unsupported business conclusions merely to make the report sound complete.
