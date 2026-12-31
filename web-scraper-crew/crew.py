"""CrewAI definition for web-scraper-crew using @CrewBase."""

from __future__ import annotations

import os

from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import ScrapeWebsiteTool

from tools import ExtractBookRatingsTool, SaveBooksAndStatsTool


def build_llm() -> LLM:
    """Create a configurable LLM instance from the MODEL environment variable."""
    model = os.getenv("MODEL", "openai/gpt-4o-mini")
    return LLM(model=model, temperature=0.1)


@CrewBase
class WebScraperCrew:
    """Sequential three-agent crew that scrapes, analyzes, and reports books."""

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    @agent
    def scraper(self) -> Agent:
        return Agent(
            config=self.agents_config["scraper"],  # type: ignore[index]
            tools=[ScrapeWebsiteTool()],
            llm=build_llm(),
            verbose=True,
        )

    @agent
    def analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["analyst"],  # type: ignore[index]
            tools=[ExtractBookRatingsTool(), SaveBooksAndStatsTool()],
            llm=build_llm(),
            verbose=True,
        )

    @agent
    def writer(self) -> Agent:
        return Agent(
            config=self.agents_config["writer"],  # type: ignore[index]
            llm=build_llm(),
            verbose=True,
        )

    @task
    def scrape_task(self) -> Task:
        return Task(
            config=self.tasks_config["scrape_task"],  # type: ignore[index]
        )

    @task
    def analyze_task(self) -> Task:
        return Task(
            config=self.tasks_config["analyze_task"],  # type: ignore[index]
        )

    @task
    def report_task(self) -> Task:
        return Task(
            config=self.tasks_config["report_task"],  # type: ignore[index]
        )

    @crew
    def crew(self) -> Crew:
        """Assemble the sequential CrewAI pipeline."""
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
