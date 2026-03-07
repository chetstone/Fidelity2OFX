print("F2O F2O_DBgather.py  Dated 2026/2/1 improved2")
#create CSV for use to help produce OFX files later. Save CUSIP info and more.

#each user would run this on fidelity OFX files from while Fidelity OFX working.
#invoke with pathname as argument, or make that a folder, and all fid*.ofx get processed.


# for ARGV, I need to invoke with something like
#    python F2O_DBgather.py  C:\Users\t\Documents\mn\ps_dev\xfr\FIDELITY20230311050809665783.ofx
#    python F2O_DBgather.py   "C:\Users\t\Documents\mn\ps_dev\xfr\"
#known deficiency: does not check for change in CUSIP during subsequent gathers. Should be minor.

import sys, re, csv, string 
import glob
import os.path
import pdb
#import win32gui as w32
#from win32con import *

#global variables
#
from inspect import currentframe

def debug_print(arg):
  if DEBUG>0:
    frameinfo = currentframe()
    print(frameinfo.f_back.f_lineno,":",arg)

def DBGather_logit(msg):
  global DBGather_log_ctr
  if DBGather_log_ctr==0:
    file_mode="w" #start with empty file
  else:
    file_mode="a" #append
  with open("DBGather_log.txt",file_mode) as lf:
    lf.write(msg)
  DBGather_log_ctr+=1

   
def findTickerInBiga(the_ticker): #if found, returns index, if not found, return -1
  global biga #the table of ticker info
  i=len(biga)-1 #local variable for indexing
  while i>=0:
    try:
      if (the_ticker==biga[i][0]):
        #print("found, and i =",i)
        break
      else: 
        i-=1 #decrement index i
    except:
      print("the_ticker=",the_ticker)
      print("i=",i," so look at line ",i+1,"in file F2O_DB.csv")
      print("biga[i]=",biga[i])
      print("len(biga)=",len(biga))
      if DEBUG>1: pdb.set_trace() #breakpoint
      i-=1 #decrement index i
      
  return i #if not found, return -1, else return index

DEBUG=0    
debug_print("GGGGGGGGGGGGG begin GGGGGGGGGGGGGGGGGGGGGGGGGGG")

DBGather_log_ctr=0 #global variable to know if log file should start fresh

the_files=[] #declare as a list
#print ("sys.argv[0]= ",sys.argv[0])
debug_print ("len sys.argv= "+str(len(sys.argv))+str(sys.argv))

try: 
  if len(sys.argv)>2:
    DEBUG=int(sys.argv[2]) #second param will set debug level
except:
  print("Optional second param must be a number, such as 2. Ignoring ",sys.argv[2])
  

if DEBUG>1: pdb.set_trace() #keeping it for debug purposes.
if len(sys.argv)>1: #there is an argument(parameter)
  debug_print ("DEBUG=="+ str(DEBUG)) #debug line
  debug_print ("sys.argv: "+ str(sys.argv)) #debug line
  param1=sys.argv[1] #making string that will represent the param1
  #param1 is the *.ofx filename OR a folder path ending with \
  #print ("param1 from sys.argv[1]",param1)

    #now to decide if the parameter is a pathname, ending in \ character
  if (os.path.isdir(param1)): # note r"\" would not work... 
    #old print(r"arg must not end ends with \\, and a folder path was passed")
    file_type = r'\fidelity*.ofx'
    files_list = glob.glob(param1 + file_type)
    
    debug_print ("our set of files is "+str(files_list))
    
  elif string.upper(param1[-3:])=="OFX": #last 3 characters of param
    print("arg ends with ofx")
    files_list=[param1] #a single element list containing a string.
    
  else: #did not detect *.ofx file or a foldername\
    print("did not make sense of ",param1)
    print("Try this Windows command: dir ",param1)
    print("if directory(folder),  may or may not not have trailing backslash")
    files_list=[] #empty list
    debug_print("did not detect *.ofx file or a foldername " +str(sys.argv)) #qq
    if DEBUG>2: pdb.set_trace() #breakpoint
    sys.exit("problem")

  
else:
    print ("no-params error   ", sys.argv)
    sys.exit("No parameter was passed")

debug_print("so here is the file list: "+str(files_list))

#read current DB into biga. biga needs to be 2 dimension list. dim 1 is line, and dim 2 is column
if os.path.isfile("F2O_DB.csv"): #will build on current DB
    with open("F2O_DB.csv") as f: #move into initialization. make the file be F2O_DB.csv, maybe inside files loop??
        reader = csv.reader(f)
        biga = list(reader) #read what we have 
    #debug_print(" biga loaded from F2O_DB.csv") #qq
    #pdb.set_trace() #breakpoint
    #print (biga[1][2])  #qq assumed ...
    debug_print("len (biga) at the beginning :"+ str(len(biga))) #qq
else: 
     biga = [] # F2O_DB.csv does not yet exist.

for filename in files_list:
  #### begin processing single file

  ofxfile1= open(filename,'r') # open for read in current directory
  #print ("filename= ",param1)
      # Input file read in as parameter. Output file fixed in this case.

  ofx=ofxfile1.read()
  split_ofx=ofx.split("<SECLIST>") #expct split_ofx[1] to have the symbol/cusip info
  if len(split_ofx)>1:
    # to proceed, need len(split_ofx)>1, elxe no SECLIST
    symbol_info=split_ofx[1]

    #Making pieces for each security
    ofx_pieces= re.split("</(STOCK|MF|OPT|OTHER|DEBT)INFO>",symbol_info,10000,re.MULTILINE) #should get many

    #if i is index of pairs, then the content of piece [i*2] and type string is  piece [i*2]+1; happy accident
       
    #begin processing   

    pair_i=0 #loop innrc
    last_pair_i= (len(ofx_pieces)-1)  #An integer
    while pair_i< last_pair_i:
      #processing each investment. 
      this_type= ofx_pieces[pair_i+1] #save for later
      #group numbering always starts at 1.  
      if (this_type=="DEBT"): #less likely

        pat_DEBT=re.compile(r"<(\w+)INFO>.*?<SECINFO>.*?<UNIQUEID>(\w+).*?<SECNAME>([\w -#!;&()]*).*?<(?:TICKER|FIID)>(\w+).*?<PARVALUE>(\w+).*?<DEBTTYPE>(\w+).*?<DTMAT>(\d+)",re.DOTALL)
        #  1 type C                     2 CUSIP B           3 name D        4  symbol A  
               # 5 <PARVALUE>E   6 <DEBTTYPE> F      7 <DTMAT> G
        match = re.search(pat_DEBT, ofx_pieces[pair_i])
        debt_debug=re.findall(pat_DEBT, ofx_pieces[pair_i])
        debug_print(str(debt_debug))

        if match:
         #passing the  ticker
          i=findTickerInBiga(match.group(4)) #passsing the  ticker
          if i < 0: # ticker not already in biga
            biga.append([match.group(4),match.group(2),match.group(1),match.group(3),match.group(5),match.group(6),match.group(7)])
            debug_print ("from pattern got  "+str(debt_debug)) #qq
            print  ("wrote it into biga as ",[match.group(4),match.group(2),match.group(1),match.group(3),match.group(5),match.group(6),match.group(7)])
            
        else:
          debug_print("expected DEBT match;  filename "+filename) #qq prints line number of no-match DEBT
          #end DEBT processing
          #continue # in case debugging stuff above has been commented out
        
      elif (this_type=="OPT"): #less likely
        
        #in postions, leading '-' in ticker and quantity mean short as in sell to open.
        
        debug_print("OPTINFO: OPT , ofx_pieces: "+str(ofx_pieces[pair_i])) #qq
        #pdb.set_trace() #qq breakpoint 

        pat_OPT=re.compile(r"<(\w+)INFO>.*?<SECINFO>.*?<UNIQUEID>(\w+).*?<SECNAME>([\w -#!;&()]*).*?<(?:TICKER|FIID)>[-]?(\w+).*?<DTASOF>.*?<OPTTYPE>(\w+).*?<STRIKEPRICE>([.\d]+).*?<DTEXPIRE>(\d+).*?<SHPERCTRCT>(\d+)\W",re.DOTALL)
        #the "[-]?" strips leading minus from ticker.; the ".*?" is non-greedy
        match = re.search(pat_OPT, ofx_pieces[pair_i])
        if match:
          debug_print("OPTINFO found!") #qq
          #

          # #CSV line organization for OPT
          #Ticker_A=group4,CUSIP_B=group2,TYPE_C=this_type=group1,SECNAME_D=group3
          #OPTTYPE=group(5),STRIKEPRICE=group(6),<DTEXPIRE>=group(7),SHPERCTRCT=group(8)
          # 
          #passing the  ticker
          i=findTickerInBiga(match.group(4)) #passing the  ticker; i-1
          if i < 0: # ticker not already in biga
            biga.append([match.group(4),match.group(2),this_type,match.group(3),
             match.group(4),match.group(5),match.group(6),match.group(7),match.group(8)])
            debug_print("adding new line that will go into CSV. CUSIP is "+str(match.group(2))+"; ticker is "+str(match.group(4)))
        else:  #matching entry found in biga[i] 
          debug_print('OPTINFO, but  no pat_OPT match found!') #qq
          if DEBUG>3: pdb.set_trace()
          DBGather_logit("OPTINFO, but  no pat_OPT match found\n"+str(ofx_pieces[pair_i]))
          

          continue

        #####end OPT processing
      else: #is STOCK|MF|OTHER, all processed similarly with pat pattern.
        #piece to process is in ofx_pieces[pair_i]  
        #  "<SECNAME>([^\\]*)" #match any character except backslash
        DBpat=re.compile(r"<(\w+)INFO>.*?<SECINFO>.*?<UNIQUEID>(\w+).*?<SECNAME>([\w -#!;&()]*).*?<(?:TICKER|FIID)>(\w+)\W",re.DOTALL)
        #    1 type C                     2 CUSIP B           3 name D        4   symbol A          
         # in fidcsv3.py, DB_Ticker=0;DB_Cusip=1;DB_Type=2;DB_Secname=3 #literals for SecDB element index
        DBmatch = DBpat.search(ofx_pieces[pair_i])
        
        if DBmatch: 
          #print('found!')
          #founds+=1 #increment
          #if(founds < 8): print (" match groups: ", match.group(1)," $ ",match.group(2)," $ ",match.group(3)) #qq
          # #CSV line organization for stock, MF, OTHER:
          #Ticker=group2,CUSIP=group3,TYPE=this_type,SECNAME(CSV column A...D)=group1 
          #            3             1                                                2
          i=findTickerInBiga(DBmatch.group(4)) #passing the  ticker
          if i < 0: # ticker not already in biga, add a new line to the CSV
            biga.append([DBmatch.group(4),DBmatch.group(2),DBmatch.group(1),DBmatch.group(3)])
             #                 Symbol         CUSIP           Type             name
            #print ("i= ",i) #qq
            debug_print("adding new line for OPT that will go into CSV. Ticker is "+str(DBmatch.group(4)))
        else:
          #print('not found! ', notfounds)
          #Ticker,CUSIP,TYPE,SECNAME (CSV column A...
          
          #debug_print("handling of this info: "+str(ofx_pieces[pair_i])) #qq
          if DEBUG>3: pdb.set_trace()
          DBGather_logit("The item that did not match is\n"+str(ofx_pieces[pair_i]))

        #  end of processing one line
        #array populated. Let's generate a csv:

      
      #stuff

      pair_i=pair_i+2 #loop counter by 2
      #end processing loop
      
debug_print("preparing to write to F2O_DB.csv ") #qq
      
with open("F2O_DB.csv", "wb") as f: #wb is write binary
  writer = csv.writer(f)
  writer.writerows(biga) #YES, makes proper *.csv
    
#ending processing

print 'Ran F2O_DBgather.py\n  to process files @ ', param1,'\n    and updated "F2O_DB.csv" file.'





