import json
import sys
import urllib.request
from collections import Counter

MODEL = "qwen2.5:1.5b"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

report_file = sys.argv[1] if len(sys.argv) > 1 else "trivy-report.json"

# Read Trivy JSON report
with open(report_file, "r") as file:
    report = json.load(file)

counts = Counter()
important_findings = []

# Extract verified vulnerability information
for result in report.get("Results", []):
    for vuln in result.get("Vulnerabilities", []) or []:
        severity = vuln.get("Severity", "UNKNOWN")
        counts[severity] += 1

        if severity in ["CRITICAL", "HIGH"]:
            important_findings.append({
                "id": vuln.get("VulnerabilityID", "Unknown"),
                "severity": severity,
                "package": vuln.get("PkgName", "Unknown"),
                "installed_version": vuln.get("InstalledVersion", "Unknown"),
                "fixed_version": vuln.get("FixedVersion") or "No fix listed",
                "title": vuln.get("Title", "No title"),
                "description": (vuln.get("Description") or "")[:250]
            })

# Generate exact statistics using Python
severities = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"]
total = sum(counts.values())

verified_report = [
    "# AI-Assisted DevSecOps Security Report",
    "",
    "## 1. Verified Trivy Scan Results",
    "",
    f"**Total vulnerabilities: {total}**",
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
    verified_report.append("No HIGH or CRITICAL findings were reported by Trivy.")

# Ask AI only to explain the supplied findings
print("Sending vulnerability details to Qwen AI...")

prompt = f"""
You are a cybersecurity remediation assistant.

The following information comes from a Trivy Docker image scan:
{json.dumps(important_findings[:8], indent=2)}

Your task is to provide GENERAL remediation guidance.

Rules:
- Do not explain individual CVEs.
- Do not repeat vulnerability IDs.
- Do not invent technical details or attack methods.
- Do not invent package versions or fixed versions.
- Do not calculate vulnerability counts.
- Do not claim that a vulnerability is fixed.
- Recommend checking official Debian security advisories
  and package maintainers for available patches.
- If no fixed version is listed, recommend monitoring
  official security updates.
- Explain the importance of rebuilding and rescanning
  the Docker image after updates.
- Keep the language simple and the report concise.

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

try:
    with urllib.request.urlopen(request, timeout=600) as response:
        result = json.loads(response.read().decode("utf-8"))

    ai_report = result.get("response", "").strip()

    if not ai_report:
        raise RuntimeError("Qwen returned an empty response.")

    verified_report.extend([
        "",
        "## 3. AI Explanation and Recommendations",
        "",
        "> AI-generated guidance. Verify recommendations against official security advisories.",
        "",
        ai_report
    ])

    with open("ai-security-report.md", "w") as file:
        file.write("\n".join(verified_report))

    print("\nAI analysis completed successfully!")
    print("Report saved as: ai-security-report.md")

    print("\n----- VERIFIED VULNERABILITY COUNTS -----")
    for severity in severities:
        print(f"{severity}: {counts[severity]}")
    print(f"TOTAL: {total}")

except Exception as error:
    # Save the verified scan results even if AI is unavailable
    with open("ai-security-report.md", "w") as file:
        file.write("\n".join(verified_report))

    print("\nVerified Trivy report saved.")
    print("AI analysis failed:", error)
    sys.exit(1)
