import os

# Example 1
# Specify path
path = '/usr/local/bin/'

# Check whether the specified path exists or not
isExist = os.path.exists(path)
print(isExist)

# Example 2
# Specify path
path = '/home/User/Desktop/file.txt'

# Check whether the specified path exists or not
isExist = os.path.exists(r"Z:\SUPGDP\PSS_REGIONAIS")
print(isExist)
