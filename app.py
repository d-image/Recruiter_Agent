# Streamlit Web Application
import streamlit as st
import asyncio
import os
from datetime import datetime
from pathlib import Path
from streamlit_option_menu import option_menu
from agents.orchestrator import OrchestratorAgent
from utils.logger import setup_logger
from utils.exceptions import ResumeProcessingError

from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
import threading

# Configure Streamlit page
def configure_page():
    try:
        st.set_page_config(
            page_title="AI Recruiter Agency",
            page_icon="🤖",
            layout="wide",
            initial_sidebar_state="expanded",
        )
    except st.errors.StreamlitAPIException:
        pass

configure_page()

# Initialize logger
logger = setup_logger()

# Custom CSS
def apply_custom_css():
    try:
        st.markdown(
            """
            <style>
                /* Main background and text */
                .stApp {
                    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                }
                
                /* Title and Header styling */
                h1, h2, h3 {
                    color: #87CEEB !important; /* Sky Blue */
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                }
                
                /* Sidebar styling */
                section[data-testid="stSidebar"] {
                    background-color: #2D3436 !important;
                    color: white !important;
                }
                section[data-testid="stSidebar"] .stMarkdown {
                    color: #FFB6C1 !important; /* Light Pink */
                }
                
                /* Progress bar styling */
                .stProgress .st-bo {
                    background-color: #FF69B4 !important; /* Hot Pink */
                }
                
                /* Tab styling */
                .stTabs [data-baseweb="tab-list"] {
                    gap: 10px;
                    background-color: transparent;
                }
                .stTabs [data-baseweb="tab"] {
                    height: 50px;
                    background-color: #f0f2f6;
                    border-radius: 5px 5px 0px 0px;
                    color: #87CEEB;
                    font-weight: bold;
                    padding: 10px 20px;
                }
                .stTabs [aria-selected="true"] {
                    background-color: #87CEEB !important;
                    color: white !important;
                    border-bottom: 3px solid #FF69B4 !important;
                }
                
                /* Button styling */
                .stButton>button {
                    background-color: #87CEEB;
                    color: white;
                    border-radius: 20px;
                    border: none;
                    padding: 10px 25px;
                    transition: all 0.3s ease;
                }
                .stButton>button:hover {
                    background-color: #FF69B4;
                    box-shadow: 0 4px 8px rgba(0,0,0,0.2);
                    transform: translateY(-2px);
                }
                
                /* Metric styling */
                [data-testid="stMetricValue"] {
                    color: #FF69B4 !important;
                }
                
                /* Info/Success/Warning boxes */
                .stAlert {
                    border-radius: 10px;
                    border-left: 5px solid #87CEEB;
                }
                div[data-testid="stNotification"] {
                    background-color: rgba(135, 206, 235, 0.1);
                }
                
                /* Custom text classes */
                .success-text {
                    color: #00c853;
                    font-weight: bold;
                }
                .warning-text {
                    color: #ffd700;
                }
                .error-text {
                    color: #ff5252;
                }
                
                /* Card-like container */
                .st-emotion-cache-1v0mbdj.e115fcil1 {
                    border: 1px solid #ddd;
                    border-radius: 15px;
                    padding: 25px;
                    background-color: white;
                    box-shadow: 0 4px 6px rgba(0,0,0,0.05);
                }
            </style>
        """,
            unsafe_allow_html=True,
        )
    except st.errors.StreamlitAPIException:
        pass

apply_custom_css()


async def process_resume(file_path: str, progress=None) -> dict:
    """Process resume through the AI recruitment pipeline"""
    try:
        orchestrator = OrchestratorAgent()
        resume_data = {
            "file_path": file_path,
            "submission_timestamp": datetime.now().isoformat(),
        }
        return await orchestrator.process_application(resume_data, progress=progress)
    except Exception as e:
        logger.error(f"Error processing resume: {str(e)}")
        raise


def save_uploaded_file(uploaded_file) -> str:
    """Save uploaded file and return the file path"""
    try:
        # Create uploads directory if it doesn't exist
        save_dir = Path("uploads")
        save_dir.mkdir(exist_ok=True)

        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = save_dir / f"resume_{timestamp}_{uploaded_file.name}"

        # Save the file
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        return str(file_path)
    except Exception as e:
        st.error(f"Error saving file: {str(e)}")
        raise


def main():
    # Sidebar navigation
    with st.sidebar:
        st.image(
            "https://img.icons8.com/resume",
            width=50,
        )
        st.title("AI Recruiter Agency")
        selected = option_menu(
            menu_title="Navigation",
            options=["Upload Resume", "About"],
            icons=["cloud-upload", "info-circle"],
            menu_icon="cast",
            default_index=0,
            styles={
                "container": {"padding": "5!important", "background-color": "#2D3436"},
                "icon": {"color": "#FFB6C1", "font-size": "25px"},
                "nav-link": {
                    "font-size": "16px",
                    "text-align": "left",
                    "margin": "0px",
                    "--hover-color": "#87CEEB",
                    "color": "white",
                },
                "nav-link-selected": {"background-color": "#FF69B4"},
            },
        )

    if selected == "Upload Resume":
        st.header("📄 Resume Analysis")
        st.write("Upload a resume to get AI-powered insights and job matches.")

        uploaded_file = st.file_uploader(
            "Choose a PDF resume file",
            type=["pdf"],
            help="Upload a PDF resume to analyze",
        )

        if uploaded_file:
            try:
                with st.spinner("Saving uploaded file..."):
                    file_path = save_uploaded_file(uploaded_file)

                st.info("Resume uploaded successfully! Processing...")

                # Create placeholder for progress bar
                progress_bar = st.progress(0)
                status_text = st.empty()

                # Process resume
                try:
                    ctx = get_script_run_ctx()

                    def report(stage, pct):
                        if ctx:
                            add_script_run_ctx(threading.current_thread(), ctx)
                        texts = {
                            "extraction": "Extracting resume...",
                            "analysis": "Analyzing resume...",
                            "matching": "Matching jobs...",
                            "screening": "Screening candidate...",
                            "recommendation": "Generating recommendation...",
                            "error": "Error during processing",
                        }
                        status_text.text(texts.get(stage, "Processing..."))
                        progress_bar.progress(pct)

                    result = asyncio.run(process_resume(file_path, report))

                    if result["status"] == "completed":
                        progress_bar.progress(100)
                        status_text.text("Analysis complete!")

                        # Display results in tabs
                        tab1, tab2, tab3, tab4 = st.tabs(
                            [
                                "📊 Analysis",
                                "💼 Job Matches",
                                "🎯 Screening",
                                "💡 Recommendation",
                            ]
                        )

                        with tab1:
                            st.subheader("Skills Analysis")
                            st.write(result["analysis_results"]["skills_analysis"])
                            st.metric(
                                "Confidence Score",
                                f"{result['analysis_results']['confidence_score']:.0%}",
                            )

                        with tab2:
                            st.subheader("Matched Positions")
                            if not result["job_matches"]["matched_jobs"]:
                                st.warning("No suitable positions found.")

                            seen_titles = (
                                set()
                            )  # Track seen job titles to avoid duplicates

                            for job in result["job_matches"]["matched_jobs"]:
                                if job["title"] in seen_titles:
                                    continue
                                seen_titles.add(job["title"])

                                with st.container():
                                    col1, col2, col3 = st.columns([2, 1, 1])
                                    with col1:
                                        st.write(f"**{job['title']}**")
                                    with col2:
                                        st.write(
                                            f"Match: {job.get('match_score', 'N/A')}"
                                        )
                                    with col3:
                                        st.write(f"📍 {job.get('location', 'N/A')}")
                                st.divider()

                        with tab3:
                            st.subheader("Screening Results")
                            st.metric(
                                "Screening Score",
                                f"{result['screening_results']['screening_score']}%",
                            )
                            st.write(result["screening_results"]["screening_report"])

                        with tab4:
                            st.subheader("Final Recommendation")
                            st.info(
                                result["final_recommendation"]["final_recommendation"],
                                icon="💡",
                            )

                        # Save results
                        output_dir = Path("results")
                        output_dir.mkdir(exist_ok=True)
                        output_file = (
                            output_dir
                            / f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                        )

                        with open(output_file, "w") as f:
                            f.write(str(result))

                        st.success(f"Results saved to: {output_file}")

                    else:
                        st.error(
                            f"Process failed at stage: {result['current_stage']}\n"
                            f"Error: {result.get('error', 'Unknown error')}"
                        )

                except Exception as e:
                    st.error(f"Error processing resume: {str(e)}")
                    logger.error(f"Processing error: {str(e)}", exc_info=True)

                finally:
                    # Cleanup uploaded file
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        logger.error(f"Error removing temporary file: {str(e)}")

            except Exception as e:
                st.error(f"Error handling file upload: {str(e)}")
                logger.error(f"Upload error: {str(e)}", exc_info=True)

    elif selected == "About":
        st.header("About AI Recruiter Agency")
        st.write(
            """
        Welcome to AI Recruiter Agency, a cutting-edge recruitment analysis system powered by:
        
        - **Ollama (llama3.2)**: Advanced language model for natural language processing
        - **Swarm Framework**: Coordinated AI agents for specialized tasks
        - **Streamlit**: Modern web interface for easy interaction
        
        Our system uses specialized AI agents to:
        1. 📄 Extract information from resumes
        2. 🔍 Analyze candidate profiles
        3. 🎯 Match with suitable positions
        4. 👥 Screen candidates
        5. 💡 Provide detailed recommendations
        
        Upload a resume to experience AI-powered recruitment analysis!
        """
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        if "ScriptRunContext" in str(e) or "streamlit run" in str(e):
            print("\n" + "="*50)
            print("ERROR: Streamlit app must be run with:")
            print("streamlit run app.py")
            print("="*50 + "\n")
        else:
            raise e


# == Command Line Interface (CLI) ==
# == to run use: python3 app.py resumes/sample_resume.pdf ==
# import asyncio
# import os
# import sys
# from datetime import datetime
# from rich.console import Console
# from rich.panel import Panel
# from rich.progress import Progress, SpinnerColumn, TextColumn
# from rich.table import Table
# from agents.orchestrator import OrchestratorAgent
# from utils.logger import setup_logger
# from utils.exceptions import ResumeProcessingError

# # Initialize Rich console for beautiful CLI output
# console = Console()
# logger = setup_logger()


# async def process_resume(file_path: str) -> None:
#     """Process a resume through the AI recruitment pipeline"""
#     try:
#         # Validate input file
#         if not os.path.exists(file_path):
#             raise FileNotFoundError(f"Resume not found at {file_path}")

#         if not file_path.lower().endswith(".pdf"):
#             raise ValueError("Please provide a PDF resume file")

#         logger.info(f"Starting recruitment process for: {os.path.basename(file_path)}")

#         # Display welcome banner
#         console.print(
#             Panel.fit(
#                 "[bold blue]AI Recruitment Agency[/bold blue]\n"
#                 "[dim]Powered by Ollama (llama2) and Swarm Framework[/dim]",
#                 border_style="blue",
#             )
#         )

#         # Initialize orchestrator
#         orchestrator = OrchestratorAgent()

#         # Prepare resume data
#         resume_data = {
#             "file_path": file_path,
#             "submission_timestamp": datetime.now().isoformat(),
#         }

#         # Process with progress indication
#         with Progress(
#             SpinnerColumn(),
#             TextColumn("[progress.description]{task.description}"),
#             console=console,
#         ) as progress:
#             task = progress.add_task("[cyan]Processing resume...", total=None)
#             result = await orchestrator.process_application(resume_data)
#             progress.update(task, completed=True)

#         if result["status"] == "completed":
#             logger.info("Resume processing completed successfully")

#             # Create results table
#             table = Table(
#                 title="Analysis Summary", show_header=True, header_style="bold magenta"
#             )
#             table.add_column("Category", style="cyan")
#             table.add_column("Details", style="white")

#             # Add analysis results
#             table.add_row(
#                 "Skills Analysis", str(result["analysis_results"]["skills_analysis"])
#             )
#             table.add_row(
#                 "Confidence Score",
#                 f"{result['analysis_results']['confidence_score']:.2%}",
#             )

#             console.print("\n", table)

#             # Display job matches
#             matches_table = Table(
#                 title="Job Matches", show_header=True, header_style="bold green"
#             )
#             matches_table.add_column("Position", style="cyan")
#             matches_table.add_column("Match Score", style="white")
#             matches_table.add_column("Location", style="white")

#             for job in result["job_matches"]["matched_jobs"]:
#                 matches_table.add_row(
#                     job["title"],
#                     f"{job.get('match_score', 'N/A')}",
#                     job.get("location", "N/A"),
#                 )

#             console.print("\n", matches_table)

#             # Display screening results
#             console.print(
#                 Panel(
#                     f"[bold]Screening Score:[/bold] {result['screening_results']['screening_score']}%\n\n"
#                     f"{result['screening_results']['screening_report']}",
#                     title="Screening Results",
#                     border_style="green",
#                 )
#             )

#             # Display final recommendation
#             console.print(
#                 Panel(
#                     result["final_recommendation"]["final_recommendation"],
#                     title="Final Recommendation",
#                     border_style="blue",
#                 )
#             )

#             # Save results to file
#             output_dir = "results"
#             if not os.path.exists(output_dir):
#                 os.makedirs(output_dir)

#             output_file = os.path.join(
#                 output_dir, f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
#             )

#             with open(output_file, "w") as f:
#                 f.write("AI Recruitment Analysis Results\n")
#                 f.write("=" * 50 + "\n\n")
#                 f.write(f"Resume: {os.path.basename(file_path)}\n")
#                 f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
#                 f.write("Analysis Summary\n")
#                 f.write("-" * 20 + "\n")
#                 f.write(
#                     f"Skills Analysis: {result['analysis_results']['skills_analysis']}\n"
#                 )
#                 f.write(
#                     f"Confidence Score: {result['analysis_results']['confidence_score']:.2%}\n\n"
#                 )
#                 f.write("Job Matches\n")
#                 f.write("-" * 20 + "\n")
#                 for job in result["job_matches"]["matched_jobs"]:
#                     f.write(f"\nPosition: {job['title']}\n")
#                     f.write(f"Match Score: {job.get('match_score', 'N/A')}\n")
#                     f.write(f"Location: {job.get('location', 'N/A')}\n")
#                 f.write("\nScreening Results\n")
#                 f.write("-" * 20 + "\n")
#                 f.write(f"Score: {result['screening_results']['screening_score']}%\n")
#                 f.write(
#                     f"Report: {result['screening_results']['screening_report']}\n\n"
#                 )
#                 f.write("Final Recommendation\n")
#                 f.write("-" * 20 + "\n")
#                 f.write(str(result["final_recommendation"]["final_recommendation"]))

#             console.print(f"\n[green]✓[/green] Results saved to: {output_file}")

#         else:
#             error_msg = f"Process failed at stage: {result['current_stage']}"
#             if "error" in result:
#                 error_msg += f"\nError: {result['error']}"
#             logger.error(error_msg)
#             console.print(f"\n[red]✗[/red] {error_msg}")

#     except FileNotFoundError as e:
#         logger.error(f"File error: {str(e)}")
#         console.print(f"[red]Error:[/red] {str(e)}")
#     except ValueError as e:
#         logger.error(f"Validation error: {str(e)}")
#         console.print(f"[red]Error:[/red] {str(e)}")
#     except ResumeProcessingError as e:
#         logger.error(f"Processing error: {str(e)}")
#         console.print(f"[red]Error:[/red] {str(e)}")
#     except Exception as e:
#         logger.error(f"Unexpected error: {str(e)}", exc_info=True)
#         console.print(f"[red]✗ An unexpected error occurred:[/red] {str(e)}")


# def main():
#     """Main entry point for the AI recruitment system"""
#     import argparse

#     parser = argparse.ArgumentParser(
#         description="AI Recruitment Agency - Resume Processing System",
#         formatter_class=argparse.RawDescriptionHelpFormatter,
#         epilog="""
# Examples:
#     python main.py path/to/resume.pdf
#     python main.py --help
#         """,
#     )

#     parser.add_argument("resume_path", help="Path to the PDF resume file to process")

#     parser.add_argument("--verbose", action="store_true", help="Enable verbose output")

#     args = parser.parse_args()

#     if args.verbose:
#         console.print("[yellow]Running in verbose mode[/yellow]")

#     try:
#         asyncio.run(process_resume(args.resume_path))
#     except KeyboardInterrupt:
#         console.print("\n[yellow]Process interrupted by user[/yellow]")
#         sys.exit(1)


# if __name__ == "__main__":
#     main()
