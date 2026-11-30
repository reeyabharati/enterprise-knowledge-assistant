import sys

from app.extract import extract_pages

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python -m app.show_page nist_csf_2_0.pdf 5")
        sys.exit(1)

    file_name, page_number = sys.argv[1], int(sys.argv[2])
    for page in extract_pages(f"data/{file_name}"):
        if page["page"] == page_number:
            print(page["text"])
            break
    else:
        print("No text found on that page.")