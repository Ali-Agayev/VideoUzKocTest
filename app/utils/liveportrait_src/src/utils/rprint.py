# coding: utf-8

"""
custom print and log functions 
"""
import sys

def safe_print(*args, **kwargs):
    """
    Safe print function that filters non-ASCII characters to prevent
    'charmap' codec errors on Windows consoles.
    """
    try:
        # Construct string
        sep = kwargs.get('sep', ' ')
        end = kwargs.get('end', '\n')
        file = kwargs.get('file', sys.stdout)
        
        msg = sep.join([str(arg) for arg in args]) + end
        
        # Encode/Decode to strip non-ascii
        clean_msg = msg.encode('ascii', 'ignore').decode('ascii')
        
        if file:
            file.write(clean_msg)
            if hasattr(file, 'flush'):
                file.flush()
    except Exception:
        # Failsafe: do nothing if printing fails
        pass

# Force usage of our safe print
rprint = safe_print
rlog = safe_print
