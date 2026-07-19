from __future__ import annotations

import asyncio
import threading
import tkinter as tk
import customtkinter as ctk

from src.crawler.async_crawler import AsyncCrawler
from src.models.crawl_data import CrawlSettings, PageRecord
from src.ui.pages import DashboardPage, ExportPage, SettingsPage, TablePage
from src.utils.logger import configure_logging


class MainWindow(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.logger = configure_logging()
        self.settings_data = CrawlSettings()
        self.crawler = AsyncCrawler(self.logger)
        self.pages_data: list[PageRecord] = []
        self.title("SEO Inspector Pro - Professional Website Crawling & SEO Auditing Tool")
        self.geometry("1440x900")
        self.minsize(1180, 760)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_toolbar()
        self._build_sidebar()
        self._build_pages()
        self._build_statusbar()
        self.show_page("Dashboard")

    def _build_toolbar(self) -> None:
        bar = ctk.CTkFrame(self, height=64, corner_radius=0)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        ctk.CTkLabel(bar, text="SEO Inspector Pro", font=("Segoe UI", 22, "bold")).pack(side="left", padx=18)
        self.url_var = tk.StringVar(value="https://example.com")
        ctk.CTkEntry(bar, textvariable=self.url_var, width=520, placeholder_text="Enter website URL").pack(side="left", padx=8, pady=12)
        for text, command in [("Start", self.start_crawl), ("Pause", self.crawler.pause), ("Resume", self.crawler.resume), ("Stop", self.crawler.stop)]:
            ctk.CTkButton(bar, text=text, width=82, command=command).pack(side="left", padx=4)

    def _build_sidebar(self) -> None:
        self.sidebar = ctk.CTkFrame(self, width=210, corner_radius=0)
        self.sidebar.grid(row=1, column=0, sticky="ns")
        self.nav_names = ["Dashboard", "Pages", "SEO Analysis", "Images", "Links", "Resources", "Emails", "Social Media", "Security", "Sitemaps", "Robots.txt", "Export", "Settings"]
        for name in self.nav_names:
            ctk.CTkButton(self.sidebar, text=name, anchor="w", command=lambda n=name: self.show_page(n)).pack(fill="x", padx=12, pady=4)

    def _build_pages(self) -> None:
        self.container = ctk.CTkFrame(self, corner_radius=0)
        self.container.grid(row=1, column=1, sticky="nsew")
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)
        self.pages = {
            "Dashboard": DashboardPage(self.container),
            "Pages": TablePage(self.container, ["URL", "Status", "Title", "Depth", "Response ms", "Content Type", "Words"]),
            "SEO Analysis": TablePage(self.container, ["URL", "Score", "Severity", "Issue", "Recommendation"]),
            "Images": TablePage(self.container, ["Thumbnail", "Image URL", "ALT", "Missing ALT", "Width", "Height", "Image Size"]),
            "Links": TablePage(self.container, ["Type", "URL", "Anchor Text", "Status"]),
            "Resources": TablePage(self.container, ["Type", "URL"]),
            "Emails": TablePage(self.container, ["Email Address"]),
            "Social Media": TablePage(self.container, ["Network", "URL"]),
            "Security": TablePage(self.container, ["URL", "Header", "Value"]),
            "Sitemaps": TablePage(self.container, ["Sitemap", "Discovered URL"]),
            "Robots.txt": TablePage(self.container, ["Directive", "Value"]),
            "Export": ExportPage(self.container),
            "Settings": SettingsPage(self.container, self.settings_data),
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

    def _build_statusbar(self) -> None:
        status = ctk.CTkFrame(self, height=34, corner_radius=0)
        status.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.status_var = tk.StringVar(value="Ready")
        ctk.CTkLabel(status, textvariable=self.status_var).pack(side="left", padx=12)
        self.progress = ctk.CTkProgressBar(status, width=260)
        self.progress.set(0)
        self.progress.pack(side="right", padx=12)

    def show_page(self, name: str) -> None:
        self.pages[name].tkraise()
        self.status_var.set(f"Viewing {name}")

    def start_crawl(self) -> None:
        self.pages_data.clear()
        self._clear_tables()
        settings_page = self.pages["Settings"]
        self.settings_data.max_threads = max(1, int(settings_page.widgets["Maximum Threads"].get()))
        self.settings_data.timeout = max(5, int(settings_page.widgets["Timeout"].get()))
        self.settings_data.user_agent = settings_page.widgets["User-Agent"].get().strip() or self.settings_data.user_agent
        threading.Thread(target=self._run_crawler_thread, daemon=True).start()

    def _run_crawler_thread(self) -> None:
        asyncio.run(self.crawler.crawl(self.url_var.get(), self.settings_data, self._page_from_thread, self._progress_from_thread, self._status_from_thread))

    def _page_from_thread(self, page: PageRecord) -> None:
        self.after(0, lambda: self.add_page_record(page))

    def _progress_from_thread(self, seen: int, queued: int) -> None:
        self.after(0, lambda: self.progress.set(min(1, seen / max(1, self.settings_data.max_pages))))

    def _status_from_thread(self, status: str) -> None:
        self.after(0, lambda: self.status_var.set(status))

    def add_page_record(self, page: PageRecord) -> None:
        self.pages_data.append(page)
        self.pages["Dashboard"].update_metrics(self.pages_data)
        self.pages["Pages"].table.add_row([page.url, page.status_code, page.title, page.depth, f"{page.response_time:.0f}", page.content_type, page.word_count])
        for issue in page.seo.get("issues", []):
            self.pages["SEO Analysis"].table.add_row([page.url, page.seo.get("score", 0), issue["severity"], issue["issue"], issue["recommendation"]])
        for image in page.images:
            self.pages["Images"].table.add_row(["Preview", image.image_url, image.alt, "Yes" if not image.alt else "No", image.width, image.height, image.size])
        for link in page.internal_links + page.external_links:
            self.pages["Links"].table.add_row([link.link_type, link.url, link.anchor, link.status])
        for kind, urls in page.resources.items():
            for url in urls:
                self.pages["Resources"].table.add_row([kind, url])
        for email in sorted(page.emails):
            self.pages["Emails"].table.add_row([email])
        for network, urls in page.socials.items():
            for url in sorted(urls):
                self.pages["Social Media"].table.add_row([network, url])
        for header, value in page.security.items():
            self.pages["Security"].table.add_row([page.url, header, value])

    def _clear_tables(self) -> None:
        for page in self.pages.values():
            if hasattr(page, "table"):
                page.table.set_rows([])
