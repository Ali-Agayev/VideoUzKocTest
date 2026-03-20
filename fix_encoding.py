import os
import glob

def clean_file(filepath):
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        
        # Decode as utf-8, replace errors
        text = content.decode('utf-8')
        
        new_lines = []
        changed = False
        for line in text.splitlines():
            # Check for non-ascii
            if any(ord(c) > 127 for c in line):
                # Replace non-ascii with nothing or '?'
                new_line = ''.join(c if ord(c) < 128 else '' for c in line)
                new_lines.append(new_line)
                changed = True
                print(f"Fixed line in {filepath}: {line.strip()} -> {new_line.strip()}")
            else:
                new_lines.append(line)
        
        if changed:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write('\n'.join(new_lines) + '\n')
            print(f"Saved cleaned file: {filepath}")
            
    except Exception as e:
        print(f"Error processing {filepath}: {e}")

# Scan all python files in app/
for root, dirs, files in os.walk("app"):
    for file in files:
        if file.endswith(".py"):
            clean_file(os.path.join(root, file))

print("Cleanup complete.")
