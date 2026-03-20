import builtins
import sys

# Save original print
_original_print = builtins.print

def safe_print(*args, **kwargs):
    """
    Windows konsolu ucun tehlukesiz print funksiyasi.
    Butun non-ASCII simvollari silir.
    """
    new_args = []
    for arg in args:
        s_arg = str(arg)
        # Encode to ascii/ignore and decode back
        clean_arg = s_arg.encode('ascii', 'ignore').decode('ascii')
        new_args.append(clean_arg)
    
    try:
        # Puts output to stdout/stderr with ascii filtering
        _original_print(*new_args, **kwargs)
    except Exception:
        pass # Ignore errors during printing to avoid crashing app

def install():
    builtins.print = safe_print
    # Also attempt to patch sys.stdout.write
    original_stdout_write = sys.stdout.write
    
    def safe_stdout_write(s):
        try:
            return original_stdout_write(s.encode('ascii', 'ignore').decode('ascii'))
        except:
            return 0
            
    sys.stdout.write = safe_stdout_write
    
    # Patch stderr as well
    original_stderr_write = sys.stderr.write
    def safe_stderr_write(s):
        try:
            return original_stderr_write(s.encode('ascii', 'ignore').decode('ascii'))
        except:
            return 0
    sys.stderr.write = safe_stderr_write
    
    # Try to clean rich consoles if present
    try:
        import rich.console
        # Force legacy windows interactions or plain ascii
        pass 
    except ImportError:
        pass

install()
