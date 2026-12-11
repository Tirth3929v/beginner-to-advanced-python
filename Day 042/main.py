"""
Day 42 - Web Foundation: Intermediate HTML & Forms
Studio launcher to inspect tables, input schemas, and launch local browser server.
"""

import html
import http.server
import os
import socketserver
import sys
import urllib.parse
import webbrowser
from art import logo

# Ensure UTF-8 output encoding for Windows terminals
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PORT = 8042
HTML_FILE = os.path.join(os.path.dirname(__file__), "index.html")


class FormStudioHandler(http.server.SimpleHTTPRequestHandler):
    """Custom HTTP handler supporting GET and POST for form submissions."""

    def do_POST(self):
        """Processes submitted form fields and displays a response page."""
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length).decode("utf-8", errors="replace")
        form_data = urllib.parse.parse_qs(post_data)

        # Print formatted summary to terminal console
        print("\n" + "=" * 60)
        print(" 📨 FORM SUBMISSION RECEIVED (POST)")
        print("=" * 60)
        for key, vals in form_data.items():
            print(f"  • {key}: {', '.join(vals)}")
        print("=" * 60 + "\n")

        # Build results table for browser display
        rows_html = "".join(
            f"<tr>"
            f"<td style='padding: 10px 14px; font-weight: bold; border-bottom: 1px solid #e2e8f0; background: #f7fafc;'>{html.escape(k)}</td>"
            f"<td style='padding: 10px 14px; border-bottom: 1px solid #e2e8f0;'>{html.escape(', '.join(v))}</td>"
            f"</tr>"
            for k, v in form_data.items()
        )

        response_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Registration Submitted Successfully</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; max-width: 650px; margin: 40px auto; padding: 20px; color: #2d3748; background: #edf2f7;">
    <div style="background-color: #ffffff; padding: 35px; border: 1px solid #e2e8f0; border-radius: 8px; box-shadow: 0 4px 10px rgba(0,0,0,0.06);">
        <h2 style="color: #2b6cb0; margin-top: 0;">🎉 Form Submitted Successfully!</h2>
        <p>The Python server successfully received and processed your <strong>POST</strong> request.</p>
        
        <h3 style="margin-top: 25px; margin-bottom: 10px; color: #4a5568;">Received Form Fields:</h3>
        <table style="width: 100%; border-collapse: collapse; background: white; border: 1px solid #e2e8f0; border-radius: 6px; overflow: hidden;">
            <thead>
                <tr style="background-color: #4a5568; color: white; text-align: left;">
                    <th style="padding: 10px 14px;">Field Name</th>
                    <th style="padding: 10px 14px;">Submitted Value</th>
                </tr>
            </thead>
            <tbody>
                {rows_html if rows_html else "<tr><td colspan='2' style='padding: 14px; text-align: center;'>No fields submitted.</td></tr>"}
            </tbody>
        </table>

        <div style="margin-top: 30px; text-align: center;">
            <a href="/index.html" style="display: inline-block; background-color: #3182ce; color: white; padding: 10px 24px; text-decoration: none; border-radius: 4px; font-weight: bold;">← Back to Form & Table Studio</a>
        </div>
    </div>
</body>
</html>"""
        response_bytes = response_html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(response_bytes)))
        self.end_headers()
        self.wfile.write(response_bytes)


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def launch_web_server():
    """Starts local Python HTTP server and opens page in browser."""
    web_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(web_dir)

    handler = FormStudioHandler
    try:
        with ReusableTCPServer(("", PORT), handler) as httpd:
            print(f"\n🚀 Local HTTP Web Server started at: http://localhost:{PORT}")
            print("🌐 Opening HTML Form & Table Studio in your browser...")
            webbrowser.open(f"http://localhost:{PORT}/index.html")
            print("Press Ctrl+C to stop server.\n")
            httpd.serve_forever()
    except OSError:
        print(f"ℹ️ Port {PORT} is busy, opening HTML file directly...")
        webbrowser.open(f"file://{os.path.abspath(HTML_FILE)}")
    except (KeyboardInterrupt, EOFError):
        print("\n👋 Web server stopped.")


def explain_form_controls():
    """Prints a reference guide to HTML5 form validation and input attributes."""
    print("\n" + "=" * 70)
    print(" 📋 HTML5 FORM CONTROLS & VALIDATION REFERENCE")
    print("=" * 70)
    print("""
 1. text, email, password: Core inputs for textual data.
 2. required: Prevents form submission until user fills the field.
 3. minlength / maxlength: Enforces character count constraints.
 4. pattern: Applies Regular Expressions (RegEx) directly in client browser.
 5. radio vs checkbox:
    - type="radio": Single-choice selection within matching 'name' group.
    - type="checkbox": Multi-choice toggles.
 6. select & option: Dropdown menus with pre-selected defaults.
 7. textarea: Multi-line textual responses with adjustable rows/cols.
 8. range: Numeric slider for ratings and skill thresholds.
    """)
    print("=" * 70 + "\n")


def main():
    print(logo)
    print("Welcome to Day 42 - Intermediate HTML & Forms Studio! 📝📑\n")

    try:
        while True:
            print("Select an option:")
            print(" 1. 🚀 Launch Local Web Server & Preview Form in Browser")
            print(" 2. 📚 View HTML5 Form Validation & Control Cheat Sheet")
            print(" 3. 🚪 Exit\n")

            choice = input("👉 Enter choice (1-3): ").strip()
            if choice == "1":
                launch_web_server()
            elif choice == "2":
                explain_form_controls()
            elif choice == "3":
                print("\nExiting Day 42 Studio... Happy coding! 👋\n")
                break
            else:
                print("⚠️ Invalid choice! Please select 1-3.\n")

    except (KeyboardInterrupt, EOFError):
        print("\n\n👋 Exiting Day 42 Studio gracefully... Goodbye!\n")


if __name__ == "__main__":
    main()
