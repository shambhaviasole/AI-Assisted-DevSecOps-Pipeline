
import json
import sys
import urllib.request
import urllib.error
from collections import Counter

MODEL = "qwen2.5:1.5b"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
OUTPUT_FILE = "ai-security-report.md"

report_file = sys.argv[1] if len(sys.argv) > 1 else "trivy-report.json"

# Load and validate Trivy report
try:
    with open(report_file, "r", encoding="utf-8") as file:
        report = json.load(file)

    if not isinstance(report, dict):
        raise ValueError("Invalid Trivy report format.")

except (OSError, json.JSONDecodeError, ValueError) as error:
    print(f"Unable to read Trivy report: {error}")
    sys.exit(1)

counts = Counter()
important_findings = []
unique_cves = set()
seen_findings = set()

# Extract verified vulnerability information
for result in report.get("Results", []):
    for vuln in result.get("Vulnerabilities") or []:
        severity = (vuln.get("Severity") or "UNKNOWN").upper()
        counts[severity] += 1

        vulnerability_id = vuln.get("VulnerabilityID", "Unknown")
        package = vuln.get("PkgName", "Unknown")
        installed = vuln.get("InstalledVersion", "Unknown")

        if severity in ["CRITICAL", "HIGH"]:
            unique_cves.add(vulnerability_id)

            # Avoid duplicate package/CVE entries in the report
            key = (vulnerability_id, package, installed)

            if key in seen_findings:
                continue

            seen_findings.add(key)

            important_findings.append({
                "id": vulnerability_id,
                "severity": severity,
                "package": package,
                "installed_version": installed,
                "fixed_version": vuln.get("FixedVersion") or "No fix listed",
                "title": vuln.get("Title") or "No title"
            })

# Calculate verified statistics
severities = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"]
total = sum(counts.values())

verified_report = [
    "# AI-Assisted DevSecOps Security Report",
    "",
    "## 1. Verified Trivy Scan Results",
    "",
    f"- Total vulnerability occurrences: {total}",
    f"- Unique HIGH/CRITICAL CVE IDs: {len(unique_cves)}",
    f"- Unique HIGH/CRITICAL package findings: {len(important_findings)}",
    "",
    "| Severity | Count |",
    "|---|---:|"
]

for severity in severities:
    verified_report.append(f"| {severity} | {counts[severity]} |")

verified_report.extend([
    "",
    "## 2. Verified HIGH and CRITICAL Findings",
    ""
])

if important_findings:
    for finding in important_findings:
        verified_report.extend([
            f"### {finding['id']}",
            f"- Severity: {finding['severity']}",
            f"- Package: {finding['package']}",
            f"- Installed version: {finding['installed_version']}",
            f"- Fixed version: {finding['fixed_version']}",
            f"- Title: {finding['title']}",
            ""
        ])
else:
    verified_report.append(
        "No HIGH or CRITICAL findings were reported by Trivy."
    )

# Generate AI guidance
def generate_ai_guidance():
    print("Sending vulnerability details to Qwen AI...")

    # Limit AI input to avoid excessively large prompts
    ai_findings = important_findings[:8]

    prompt = f"""
You are a cybersecurity remediation assistant.

These are verified findings from a Trivy Docker image scan:
{json.dumps(ai_findings, indent=2)}

Provide concise and practical GENERAL remediation guidance.

Rules:
- Treat the supplied Trivy findings as the verified source.
- Do not invent vulnerabilities, CVEs, package versions or fixes.
- Do not change severity levels or calculate vulnerability counts.
- Do not claim vulnerabilities have been fixed.
- Explain that packages with no listed fixed version
  require monitoring of official security advisories.
- Recommend checking Debian security advisories and
  package maintainer guidance.
- Explain rebuilding and rescanning the Docker image.
- Avoid recommending obsolete tools.
- Use simple language suitable for a DevSecOps report.

Use these headings:
1. Security Risks
2. Recommended Remediation
3. Preventive Measures
4. Final Recommendations
"""

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": 4096
        }
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=600) as response:
        result = json.loads(response.read().decode("utf-8"))

    ai_report = result.get("response", "").strip()

    if not ai_report:
        raise RuntimeError("Qwen returned an empty response.")

    return ai_report


# Save verified results even if AI is unavailable
try:
    ai_report = generate_ai_guidance()

    verified_report.extend([
        "",
        "## 3. AI Explanation and Recommendations",
        "",
        "> AI-generated guidance. Verify recommendations against official security advisories.",
        "",
        ai_report
    ])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write("\n".join(verified_report) + "\n")

    print("\nAI analysis completed successfully!")

except Exception as error:
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write("\n".join(verified_report) + "\n")

    print("\nVerified Trivy report saved.")
    print("AI analysis failed:", error)
    sys.exit(1)

# Display verified statistics
print("\n----- VERIFIED VULNERABILITY COUNTS -----")

for severity in severities:
    print(f"{severity}: {counts[severity]}")

print(f"TOTAL: {total}")
print(f"Unique HIGH/CRITICAL CVE IDs: {len(unique_cves)}")
print(f"Unique HIGH/CRITICAL package findings: {len(important_findings)}")
print(f"\nReport saved as: {OUTPUT_FILE}")
