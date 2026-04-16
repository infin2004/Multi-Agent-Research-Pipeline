import os
import re
from pipeline import run_research_pipeline
from rich.console import Console

console = Console()

def sanitize_filename(filename):
    """Removes invalid characters and replaces spaces with underscores."""
    filename = re.sub(r'[^\w\s-]', '', filename).strip().lower()
    return re.sub(r'[-\s]+', '_', filename)

if __name__ == "__main__":
    try:
        topic = input("\n Enter a research topic :")
        if not topic.strip():
            console.print("[yellow]Topic cannot be empty. Exiting.[/yellow]")
            exit(0)
            
        # Run the pipeline (this maintains all original terminal prints)
        final_state = run_research_pipeline(topic)
        
        # Output saving logic
        if final_state and 'report' in final_state:
            os.makedirs("reports", exist_ok=True)
            
            # Generate a safe filename snippet
            safe_name = sanitize_filename(topic)
            safe_name = safe_name[:40] if len(safe_name) > 40 else safe_name
            filepath = os.path.join("reports", f"{safe_name}_report.md")
            
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(final_state['report'])
                
            console.print(f"\n[bold green]✅ Report successfully saved to: {filepath}[/bold green]")
        else:
            console.print("\n[bold red]❌ Pipeline completed but no report was generated.[/bold red]")
            
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Pipeline manually interrupted by user. Exiting...[/bold yellow]")
    except Exception as e:
        console.print(f"\n[bold red]An unexpected error occurred:[/bold red] {str(e)}")
        console.print("[dim]Suggestion: If you saw a 'RemoteProtocolError', it is likely a temporary network issue with the LLM API. Try running it again.[/dim]")
