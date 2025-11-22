import argparse

from pdf2image import convert_from_path


def main():
    parser = argparse.ArgumentParser(description='Convert PDF to PNG image')

    parser.add_argument('pdf_path',
                        type=str,
                        help='Path to the input PDF file')

    parser.add_argument('-p', '--prefix',
                        type=str,
                        default='output',
                        help='Output PNG filename prefix (default: output)')

    parser.add_argument('--first-page',
                        type=int,
                        help='First page to convert')

    parser.add_argument('--last-page',
                        type=int,
                        help='Last page to convert')

    args = parser.parse_args()

    # Validate that both first_page and last_page are provided together
    if (args.first_page is None) != (args.last_page is None):
        parser.error("--first-page and --last-page must be provided together")

    # Set page range
    first_page = args.first_page if args.first_page else 1
    last_page = args.last_page if args.last_page else 1

    # Convert PDF to images
    images = convert_from_path(args.pdf_path, first_page=first_page, last_page=last_page, dpi=500)

    # Save images with appropriate naming
    if len(images) == 1 and args.first_page is None:
        output_path = f"{args.prefix}.png"
        images[0].save(output_path, 'PNG')
        print(f"Successfully converted {args.pdf_path} to {output_path}")
    else:
        for i, image in enumerate(images, start=first_page):
            output_path = f"{args.prefix}{i}.png"
            image.save(output_path, 'PNG')
            print(f"Successfully converted page {i} to {output_path}")


if __name__ == '__main__':
    main()
