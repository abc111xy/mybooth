import time
from urllib.request import urlopen
from urllib.error import URLError
 

class net_ctl():
    '''
    Class for checking network states
    '''
    def __init__(self):
        self.connected = False
        background_thread = Thread(target=self.check_connection(), args=(net,))
        background_thread.start()

        
    def check_connection(self, net):
        try:
            urlopen('http://www.prinsenhof.de', timeout=1)
            self.connected = True
        except URLError as err: 
            self.connected = False
        time.sleep(5)
        return net.connected
        
        
ef foo(bar, baz):
  print 'hello {0}'.format(bar)
  return 'foo' + baz

pool = ThreadPool(processes=1)

async_result = pool.apply_async(foo, ('world', 'foo')) # tuple of args for foo

# do some other stuff in the main process

return_val = async_result.get()  # get the return value from your function.
