import argparse
import re
import time

from mlx_vlm import load, generate
from mlx_vlm.prompt_utils import apply_chat_template
from mlx_vlm.utils import load_config


def main():
    parser = argparse.ArgumentParser(description='Convert high resolution PNG to Markdown description')

    parser.add_argument('png_path',
                        type=str,
                        help='Path to the high resolution input PNG file')

    args = parser.parse_args()

    model, processor = load("mlx-community/DeepSeek-OCR-8bit")
    config = load_config("mlx-community/DeepSeek-OCR-8bit")

    prompt = "Transcribe all text from this document page."

    formatted_prompt = apply_chat_template(
        processor, config, prompt, num_images=1
    )

    start = time.perf_counter()

    output = generate(
        model,
        processor,
        formatted_prompt,
        args.png_path,
        max_tokens=1024,
        temperature=0.1,
        repetition_penalty=1.2,
        repetition_context_size=200,
        top_p=0.95,
    )

    end = time.perf_counter()

    cleaned_text = postprocess(output.text)

    report_metrics(cleaned_text, start, end)

    save_to_markdown(cleaned_text)


def postprocess(text):
    """Clean artifacts and normalize"""

    # Remove artifacts
    artifact_patterns = [
        r'^.*?Remove any redundant.*?\n+',
        r'^.*?unnecessary content.*?\n+',
        r'^.*?Transcribe.*?\n+',
    ]

    for pattern in artifact_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)

    # Fix weird line breaks (lines that end mid-sentence)
    lines = text.split('\n')
    fixed_lines = []

    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            fixed_lines.append('')
            continue

        # If line ends with "the", "a", "and", "of" etc., merge with next
        if i < len(lines) - 1 and line and line.split()[-1].lower() in [
            'the', 'a', 'an', 'and', 'or', 'of', 'to', 'in', 'for', 'with'
        ]:
            next_line = lines[i + 1].strip()
            if next_line and not next_line[0].isupper():
                # Merge
                continue

        fixed_lines.append(line)

    text = '\n'.join(fixed_lines)

    # Remove duplicate empty lines
    text = re.sub(r'\n\n\n+', '\n\n', text)

    return text.strip()


def calculate_flexible_metrics(text):
    """Detect multiple formatting styles"""

    # Section detection - both markdown and bold
    markdown_h3 = re.findall(r'^###\s+\d+\.', text, re.MULTILINE)
    markdown_h4 = re.findall(r'^####\s+\d+\.\d+\.', text, re.MULTILINE)
    markdown_h5 = re.findall(r'^#####\s+\d+\.\d+\.\d+\.', text, re.MULTILINE)

    bold_sections = re.findall(r'^\*\*\d+\.\**\s+\*\*', text, re.MULTILINE)
    bold_subsections = re.findall(r'^\*\*\d+\.\d+\.\*\*\s+\*\*', text, re.MULTILINE)
    bold_subsubsections = re.findall(r'^\*\*_\d+\.\d+\.\d+\._\*\*', text, re.MULTILINE)

    # Math detection - both LaTeX and Unicode
    math_latex_dollar = re.findall(r'\$[^$\n]+\$', text)
    math_latex_paren = re.findall(r'\\\([^)]+\\\)', text)
    math_unicode_times = re.findall(r'\d+×\d+', text)  # Unicode ×
    math_unicode_mult = re.findall(r'\d+\s*×\s*\d+', text)
    math_fractions = re.findall(r'\d+/\d+', text)

    total_math = (len(math_latex_dollar) + len(math_latex_paren) +
                  len(math_unicode_times) + len(math_unicode_mult) +
                  len(math_fractions))

    return {
        'word_count': len(text.split()),
        'char_count': len(text),
        'line_count': len(text.split('\n')),
        'citations': len(re.findall(r'\[\d+(?:,\s*\d+)*\]', text)),
        'math': {
            'total': total_math,
            'latex_dollar': len(math_latex_dollar),
            'latex_paren': len(math_latex_paren),
            'unicode_times': len(math_unicode_times),
            'fractions': len(math_fractions),
            'format': 'LaTeX' if math_latex_dollar else ('Unicode' if math_unicode_times else 'None')
        },
        'sections': {
            'markdown_h3': len(markdown_h3),
            'markdown_h4': len(markdown_h4),
            'markdown_h5': len(markdown_h5),
            'bold_sections': len(bold_sections),
            'bold_subsections': len(bold_subsections),
            'bold_subsubsections': len(bold_subsubsections),
            'total': (len(markdown_h3) + len(markdown_h4) + len(markdown_h5) +
                      len(bold_sections) + len(bold_subsections)),
            'format': 'Markdown' if markdown_h3 else ('Bold' if bold_sections else 'Unknown')
        },
        'figure_captions': len(re.findall(r'^Figure \d+', text, re.MULTILINE)),
    }


def save_to_markdown(text):
    timestamp = time.strftime('%Y%m%d_%H%M%S')
    filename = f"output_ocr_{timestamp}.md"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(text)


def report_metrics(text, start, end):
    metrics = calculate_flexible_metrics(text)

    print(f"⏱️  Execution: {end - start:.2f}s\n")

    print("=" * 80)
    print(text)
    print("=" * 80)

    print(f"# OCR Output - {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    print(f"# Model: mlx-community/DeepSeek-OCR-8bit\n")
    print(f"# Settings: temp=0.1, rep_penalty=1.2, max_tokens=1024\n")
    print(f"# Execution: {end - start:.2f}s | Words: {metrics['word_count']}\n\n")

    print("📊 FINAL QUALITY REPORT")
    print("-" * 60)
    print(f"📄 Content:      {metrics['word_count']} words, {metrics['line_count']} lines")
    print(f"📚 Citations:    {metrics['citations']}")
    print(f"📐 Math:         {metrics['math']['total']} expressions ({metrics['math']['format']} format)")
    print(f"   - LaTeX:      {metrics['math']['latex_dollar']}")
    print(f"   - Unicode:    {metrics['math']['unicode_times']}")
    print(f"   - Fractions:  {metrics['math']['fractions']}")
    print(f"📑 Sections:     {metrics['sections']['total']} total ({metrics['sections']['format']} format)")
    print(
        f"   - Markdown:   H3={metrics['sections']['markdown_h3']}, H4={metrics['sections']['markdown_h4']}, H5={metrics['sections']['markdown_h5']}")
    print(
        f"   - Bold:       Sec={metrics['sections']['bold_sections']}, Sub={metrics['sections']['bold_subsections']}, SubSub={metrics['sections']['bold_subsubsections']}")
    print(f"🖼️  Figures:      {metrics['figure_captions']}")
    print(f"⚡ Speed:        {end - start:.2f}s ({metrics['word_count'] / (end - start):.0f} words/sec)")

    print(f"\n{'=' * 60}")
    print("QUALITY GATES")
    print(f"{'=' * 60}")

    all_passed = True

    if 350 <= metrics['word_count'] <= 500:
        print("✅ Length: Optimal (350-500 words)")
    else:
        print(f"⚠️  Length: {metrics['word_count']} words (expected 350-500)")
        all_passed = False

    if metrics['figure_captions'] == 1:
        print("✅ Repetition: None detected")
    elif metrics['figure_captions'] > 1:
        print(f"⚠️  Repetition: {metrics['figure_captions']} figure captions")
        all_passed = False

    if metrics['math']['total'] >= 3:
        print(f"✅ Math: {metrics['math']['total']} expressions captured")
    else:
        print(f"⚠️  Math: Only {metrics['math']['total']} expressions (expected 4+)")
        all_passed = False

    if metrics['citations'] >= 5:
        print(f"✅ Citations: {metrics['citations']} found")
    else:
        print(f"⚠️  Citations: Only {metrics['citations']} (expected 5+)")
        all_passed = False

    if metrics['sections']['total'] >= 3:
        print(f"✅ Structure: {metrics['sections']['total']} sections found")
    else:
        print(f"⚠️  Structure: Only {metrics['sections']['total']} sections")
        all_passed = False

    if end - start <= 4.0:
        print(f"✅ Speed: Fast ({end - start:.2f}s)")
    else:
        print(f"⚠️  Speed: Slow ({end - start:.2f}s)")
        all_passed = False

    print(f"\n{'=' * 60}")
    if all_passed:
        print("🎉 ALL QUALITY GATES PASSED - PRODUCTION READY")
    else:
        print("⚠️  SOME QUALITY GATES FAILED - REVIEW RECOMMENDED")
    print(f"{'=' * 60}\n")

    if metrics['sections']['format'] == 'Bold':
        print("ℹ️  NOTE: Output uses bold formatting (**text**) instead of markdown headers (###)")
        print("   This may be more faithful to the source PDF formatting.")
        print("   To get markdown headers, try adding 'Use ### for headers' to the prompt.\n")

    if metrics['math']['format'] == 'Unicode':
        print("ℹ️  NOTE: Math uses Unicode symbols (×) instead of LaTeX ($...$)")
        print("   This may be more faithful to the source but less portable.")
        print("   To get LaTeX, try adding 'Use $...$ for math' to the prompt.\n")


if __name__ == '__main__':
    main()
