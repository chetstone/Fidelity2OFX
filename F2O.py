print("F2O Fidelity-specific CSV 2 OFX converter  Dated 2026/2/7 beta13B")
#fidelity csv to ofx 
#get the latest Fidelity csv files from downloads.
#produce OFX files

#run from writable folder that contains this *.py file.
#this folder receives new OFX files.
# Many changes... ADR fee and for


import os, re, csv  
import glob, inspect,sys,traceback
import os.path
import hashlib, base64
import pdb #debugger
import time #for getting market hour and day info vs positions timestamp
#from datetime import datetime
import datetime
from dateutil.parser import parse
from inspect import currentframe

# overridable CONSTANTS
DEBUG=0 #
WRITE_FOLDER=r''  #modify to suit. The .backslash says current folder.
#WRITE_FOLDER=r'\.\\' #also means current folder
#WRITE_FOLDER=r"C:\\Users\\T\\Documents\\MN\\ofx_frame\\huge\\" #elsewhere
#WRITE_FOLDER="C:/Users/T/Documents/MN/ofx_frame/huge/" #forward slash works too!
#overridealbe constants
IGNORE_BEFORE_YYYYMMDD="20230128" # intended to set date of last OFX from server, but setting low for testing.
AutoGen=0 #special mode if 1

try:
  from F2O_cfg import * # actual file is F2O_cfg.py
         #file could have one line, or more than one, that contains 
         #WRITE_FOLDER="C:/Users/T/Documents/MN/ofx_frame/huge/"
except:
  pass
  


P_AccountNumber=0;P_AccountName=1;P_Symbol=2;P_Description=3;P_Quantity=4;P_LastPrice=5
P_LastPriceChg=6;P_CurrentValue=7;P_TdyGain =8;P_TdyGain_pc=9;P_TotalGain=10
P_TotalGain_pc=11;P_PercentOfAccount=12;P_CostBasisTotal=13;P_AverageCostBasis=14;P_subacct=15
#above are globals is for indexing into a positions line.  Important ones are later corrected to individual Portfolio_Positions.csv columns.

#split_text is a copy of the current line from history.
   #variables for processing split_text[] from Accounts_History*.csv (Transactions)
 
T_date=0;T_acct_name=1;T_acct_N=2;T_action=3;T_ticker=4;T_desc=5;T_heldIn=6;T_qty=9;T_usd=10;T_price=11;T_commis=13  #qqqq
T_fees=14;T_accrued_int=15;T_amt=16;T_settle=17 #can be used to index into split_text[] #numbers on some will be overwritten


#stuff above duplicated probably;  used to index split_ptext which is from history
  #offsets into SecDB[][] or lines after split
DB_TICKER=0;DB_CUSIP=1;DB_TYPE=2;DB_SECNAME=3 #literals for SecDB element index (columns A B C D)
DB_DEBT_PAR=4;DB_DEBT_TYPE=5;DB_DEBT_DTMAT=6; #these are only used if Type is DEBT (columns E F G)
DB_OPT_reserved=4;DB_OPT_Type=5;DB_OPT_Strike=6;DB_OPT_DTEXPIRE=7;DB_OPT_SHPERCTRCT=8;
#these are only used if Type is OPT (columns E F G H I)
#stuff above can index into this_DB_line[] or SecDB[][]

def log_qq1(extra_str):
  split_text_mod=split_text
  split_text_mod[1]="Acct"+split_text[T_acct_N][-2:] #redacting acct name
  split_text_mod[2]="N000000"+split_text[T_acct_N][-2:] #redacting acct number
  str_qq=str(ln_ctr)+","+str(split_text_mod)+" : "+extra_str+"\n"  
  #redacted account name and number except last two char
  
  with open("log_qq1.csv", 'a') as file1:
    #file1.write(str_qq+"\n")
    #acct_num=
    #mod_str=
    file1.write(str_qq)



def debug_print(*arg): #Accepts 1 or two arguments.
    #First parameter is the string to print.
    #if second parameter is present, it sets the DEBUG to exceed.
    #if not present, default is zero.
    frameinfo = currentframe()
    if len(arg)==1: #then single argument was passed
      if DEBUG>0:
        print(frameinfo.f_back.f_lineno,":",arg[0])
    else:
      if DEBUG>arg[1]:
        print(frameinfo.f_back.f_lineno,":",arg[0])

def ofx_comment(arg): #string for injection into OFX file
    frameinfo = currentframe()
    if DEBUG>3:
      return  "<!--"+str(currentframe().f_back.f_lineno)+" "+str(inspect.stack()[-1][2])+": "+arg+"-->"
    else:
      return ""



#globals???
#global acct_index


#folder_path = r'C:\Users\t\Downloads'

#generate FITID from line string. Pass line content string. Return FITID
# proposed Acct_shortened, date, amount, hash_in_hex
def gen_FITID(string):  #
  #global h5_set # set to contain one day's FITID value to guarantee uniqueness
  #global h5_dup_ctr # int starts at zero
  global prev_date_str #used to tell if this is a new date.
  # may change this area for Python3 Python2 compatibility.  
  
  h5=hashlib.md5(string).digest()  #
  date_str=string[:8] #check if this is a new date. If so, clear FITID dictionary
                      #if not, put h5 into a dictionary. If match, make permutation for multiple coffees etc
  if prev_date_str == date_str: #collision possible only if same date
    #check for duplicate
    # https://python-future.org/compatible_idioms.html?highlight=unicode
    while h5 in h5_set: #qq this section in flux.
      h5_dup_ctr+=1
      h5=hashlib.md5(string+chr(h5_dup_ctr)).digest() #ensure no duplicate FITID
      if DEBUG>0:
        debug_print("FITID clash prevented #"+str(h5_dup_ctr)) #qq maybe make into log
        pdb.set_trace() #qq  
      
    
  else: #new date
    h5_set.clear #new date, so empty the set
    h5_dup_ctr=0
  
  prev_date_str=date_str #getting ready for next time

  fitid_result=base64.b32encode(h5)[:20] #use left-most 20 characters to avoid padding (could be up to 26)
  return fitid_result #a 20 character string.
 
def gen_FITID_str(string):  
  #calls gen_FITID(text) adds the stuff to make complete.
  #string parameter is the text of the whole current line
  local_FITID_str= "<FITID>"+  gen_FITID(text)+split_text[T_date][:8] +"\n"  #whole unsplit string passed
  return local_FITID_str
  
  
#runtime reading in of    
def findTickerInSecDB(the_ticker): #if found, returns index, if not found, return -1
  global SecDB #the table of  ticker info
  #print ("qq len(SecDB): ",len(SecDB)) #qq
  i=len(SecDB)-1 #local variable for indexing
  ##begin test code
 
  if the_ticker in "":
    print("should not happen... error 40")
    pdb.set_trace() #qq  


      
  ## end test code
  
  #print ("begin  , and i =",i) #qq
  the_ticker=the_ticker.lstrip(' -') #remove leading spaces and/or minus sign
  while i>=0:
    if len(SecDB[i])<4:  #possible blank line in database. Inform.  ***********
      print ("unexpected line ",i+1," in F2O_DB.csv database. Correct that please. Ignoring line.")
      i-=1 #decrement index i
      break
    elif (the_ticker==SecDB[i][0]) or ((the_ticker==SecDB[i][1])and len(the_ticker)>6): #if match the symbol or the CUSIP in F2O_cfg.py
      #print("found, and i =",i)
      break
    else:
      i-=1 #decrement index i

  if (i<0) and (phase=="OFX1"): #entry not found in F2O_DB.csv
    #but this code is specific to getting data from the history entries.
    debug_print("\n findTickerInSecDB ticker:" +the_ticker+": not in F2O_DB.csv; line_ctr:"+str(ln_ctr))
    #try to deduce what type this is
    candidate_type=deduce_type(split_text)

    #if DEBUG>3:pdb.set_trace() #qq   
    ok_db_types=('MF', 'STOCK', 'OTHER', 'OPT', 'DEBT')
    xx="dummy" #getting xx defined.
    if AutoGen==1:
      xx=candidate_type #only for special mode to build DB      
    else:
      print("\nhistory entry has\n",text)
      print("Can now add a new F2O_DB.csv entry. I suggest "+candidate_type)
      #maybe ask typo if not deducable. ....X is MF
      #for type could propose list OTHER, MF STOCK, etc
      #   Or maybe visit both positions and history.
      print("Inputs are not case-sensitive. Do not use quote characters, but do press Enter.")
      #pdb.set_trace() #qq  
      
      xx="dummy"
      while xx not in ok_db_types:
        xx=raw_input("Enter one of " +str(ok_db_types)+" :") #change raw_input to input if python 3
        if xx in "pdb":pdb.set_trace() # pdb special hidden code
        xx=xx.upper()
    #by this point, xx contains the type we are using
    if True: #so as to not have to de-indent now
      if len( the_ticker)>9:
        sub_CUSIP=re.sub("-","",the_ticker ) #mainly for option symbols remove minus\
      else:   
        sub_CUSIP=("zzzzzzzzz"+the_ticker)[-9:] #ticker preceeded by lower case z
      proposed_db_entry=[the_ticker,sub_CUSIP,xx,"","","","","",""] #big enough for any
      proposed_name=new_secname()
      proposed_db_entry[DB_SECNAME]=proposed_name
      #append to SecDB
      SecDB.append(proposed_db_entry) #adding next entry to SecDB list.
      if xx =='DEBT':
        proposed_db_entry[DB_DEBT_PAR]=1000 #Money assumes 1000
        if " ZERO " in split_text[T_desc]:
          proposed_db_entry[DB_DEBT_TYPE]="ZERO"
        else:
          proposed_db_entry[DB_DEBT_TYPE]="COUPON"
          
      elif xx =='OPT':
        if re.search("( PUT )\(",split_text[T_action]):
          proposed_db_entry[DB_OPT_Type]="PUT"
        else:
          proposed_db_entry[DB_OPT_Type]="CALL"
        #rr=" ([A-Z]{3} \d\d \d\d) [$](\d+) xxxx"
        rr=" ([A-Z]{3}) (\d\d) (\d\d) [$]([.\d]+) \(([.0-9]+) SHS\)" #what?? 
        #"  \(([.0-9]+) SHS\)" typically matching " (100 SHS) "
        #rr matches  'EXPIRED CALL (O) REALTY INCOME CORP JAN 16 26 $62.5 as of Jan-16-2026 CALL (O) REALTY INCOME CORP JAN 16 26 $62.5 (100 SHS) (Margin)' for example
        
        
        nn=re.findall(rr,split_text[T_action]) 
        if nn!=None and len(nn)>0 and len(nn[0])>0:
          proposed_db_entry[DB_OPT_Strike]=nn[0][1]
          date_mmmddyy=nn[0][0] #must convert.
          mmm_dict = {'JAN':'01','FEB': '02','MAR': '03','APR': '04','MAY': '05','JUN': '06','JUL': '07','AUG': '08','SEP': '09','OCT': '10','NOV': '11','DEC': '12'}
          newdate="20"+nn[0][2]+mmm_dict[nn[0][0]]+nn[0][1]+"120000" #built yyyymmdd date
          proposed_db_entry[DB_OPT_DTEXPIRE]=newdate
          proposed_db_entry[DB_OPT_Strike]=nn[0][3] #strike price
          proposed_db_entry[DB_OPT_SHPERCTRCT]=nn[0][4] #usually 100
          
        else:
          print("Unexpected parsing of option for "+split_text_list[T_action])
          if DEBUG>0: pdb.set_trace() #keeping this one.
          
          
          
                  
      ok_choice=('Q', 'QUIT', 'T', 'TEMPORARY', 'U', 'UPDATE') 
      i=len(SecDB)-1
      if AutoGen==1:
        xx2="UPDATE" #only for special mode to build DB      
      else:
        xx2="dummy"
      
        #i is now suitable for returning for a use as an index into SecDB
        #permitted responses
        print("Thanks... The type of the security is "+xx+"\n")
        #print("U=Updates mods to database") 
        print("T=use this new entry, but do not modify F2O_DB.csv")
        print("Q=quit the program without writing files or anything.") 
        print("U=Modify F2O_DB.csv, and continue using the new entry") 


              
      while xx2 not in ok_choice:
        xx2=raw_input("Enter one of " +str(ok_choice)+" characters :") #change raw_input to input if python 3      
        xx2=xx2.upper()
  
      if "U" in xx2:  #will add menu choices.  
        with open("F2O_DB.csv", "wb") as f: #wb is write binary
          writer = csv.writer(f)
          writer.writerows(SecDB) #YES, makes proper *.csv, writing whole SecDB list
      else:
        if "Q" in xx2:
          exit() #back to the OS.
      # if neither, keep on going without changing F2O_DB.csv

      #db_add
      debug_print("Part done add new entry")
      if DEBUG>2: pdb.set_trace() #qq  
  #the stuff from here to the return is temporary qq
  if DEBUG==44 and phase=="OFX1":
    debug_print("ln_ctr= "+str(ln_ctr)) #ln_ctr is line of history
    candidate_type=deduce_type(split_text) #qq special == 
  return i #if not found, return -1, else return index

def get_memo_nos():  #No symbol for transaction
  if "&" in split_text: pdb.set_trace() #qq Should be gone at this point.
  if DEBUG>3:
    if not split_text[T_ticker] in "": #sanity check
      debug_print("There was a symbol, unexpected "+split_text[T_ticker]+" error 39")
      pdb.set_trace() #qq  
      
    trace_lines=" "+str(currentframe().f_back.f_lineno)+" QQQ"+str(inspect.stack()[-1][2])
  else:
    trace_lines="" #only add line numbers if debugging.
  return this_action+trace_lines #genereric memo is first 32 characters
def get_memo_sym():  #There is a symbol
  if split_text[T_ticker] in "": #sanity check
    debug_print("There was no symbol, expected one, Error 38")
    pdb.set_trace() #qq  

  if "&" in split_text: pdb.set_trace() #qq Should be gone at this point.
  newmemo=this_DB_line[DB_SECNAME]
  if DEBUG>2:
    newmemo+=" "+str(currentframe().f_back.f_lineno)
  return newmemo #genereric memo is first 32 characters
 
def get_memo_auto():  #There is a symbol
  debug_print("get_memo_auto():"+split_text[T_ticker]+":",2)
  if split_text[T_ticker] in "": 
    return get_memo_nos()
  else:
    return get_memo_sym()
 
def tweak_name(proposed):
  tn=re.sub(" COM ","",proposed)
  tn=re.sub(" USD0$","",tn)
  if "&amp;" in tn[:36]:
    tn=tn[:36]
  else:
    tn=tn[:32] #max official NAME len is 32
  if DEBUG>0:
    tn+= "<!--"+str(currentframe().f_back.f_lineno)+" "+str(inspect.stack()[-1][2])+"-->"
  return(tn)
def new_secname():
  #always is a symbol
  tn=split_text[T_desc]
  if len(tn)<2: 
    debug_print("check tb in new_name, Error code 37")
    pdb.set_trace() #keep for abnormal condition
  tn=re.sub(" COM "," ",tn) #remove COM but leave one space.
  tn=re.sub("(DIVIDEND RECEIVED |ROYALTY TR PYMT |FEE CHARGED |YOU SOLD |YOU BOUGHT |BILL PAYMENT |FOREIGN TAX PAID |REDEMPTION FROM CORE ACCOUNT |REINVESTMENT |RETURN OF CAPITAL |ROYALTY TR PYMT |REDEMPTION PAYOUT )","",tn) #stuff  to not make part of the secname
  
  #would appear with previous match, so separate sub
  tn=re.sub("(PROSPECTUS UNDER SEPARATE COVER )","",tn)
  tn=re.sub(" USD0$","",tn)
  tn=re.sub("&(?!amp;)", "&amp;",tn) #replace non-escaped # chars
  if "&amp;" in tn[:70]:
    tn=tn[:36]
  else:  #max official SECNAME len is 120
    tn=tn[:120] #max official <NAME> len is 32, but we are doing SECNAME
    debug_print("proposed new: "+str(currentframe().f_back.f_lineno)+" "+str(inspect.stack()[-1][2])+"-->")
  return(tn)
    
def missing_csvs_fatal_error():
  #
  print("\n\n\n********FATAL F2O ERROR********\nF2O needs at least one Accounts_History and Portfolio_Positions file from Fidelity")
  print("Go to the Fidelity web page, and download the CSV file from the Positions and Activity web pages.\nTake the defaults, and that will put the files in the Downloads folder, where F2O defaults to looking.")
  print("Then come back and try F2O again.\nNo need to delete or rename these files between downloads. Relax. Take defaults.\nPress the Enter key to exit.")
  raw_input("Press Enter to continue...") #wait for enter key
  
  sys.exit("Missing the expected Fidelity CSV files.") #bye bye
  
 
  
  
def get_name_nos():  #no symbol. Creating name, which gets used by Money for remembering category.
  if this_desc=="No Description":
    m=re.match("(DIRECT DEPOSIT|DIRECT DEBIT|BILL PAYMENT) ([^(]+) " , split_text[T_action]) # all up to left paren    
    if m:
      #print(m.group(2)) #name replacing 
      if isinstance(m.group(2), basestring):   #is this a string, as we expect?
        return m.group(2)[:32] #ensuring 32 max.
      else: #unexpected, 
        print("Appending debug event to  log_qq1.csv") 
        log_qq1(" unexpected result in get_name_nos()")
        return "No Description available"
    else:
      return tweak_name(this_desc)
      
def get_name_sym():
  return tweak_name(this_DB_line[DB_SECNAME])

def acct_str2index(acct_str):
  #If acct_string is not already in dict_accts, add it. Then return index. 
  global dict_accts
  global ofx1
  global ofx2
  global ofx3
  
  result=dict_accts.get(acct_str) #get result if already in the dictionary
  ##pdb.set_trace() #qq
  

  if result==None: #result is integer used for indexing into several lists with per-account members. Maybe rename acct_index
    i=len(dict_accts) #first i will be zero; i is local variable
    dict_accts[acct_str]=i #one of the ways to add a key and value
    #debug_print("adding dict entry? "+str(dict_accts)) #qq
    #pdb.set_trace() #qq
    result=i #for return value for newly-added account
    #error dict_index_list[i]=acct_str #list that records names put in the dict in order  qq
    dict_index_list.append(acct_str) #list that records names put in the dict in order  qq
    ##dict_index_list.append(acct_str) #tickersetlist
    
    #grow invTransList and invPosList and tickersetlist (list of sets)
    #let's create/append the lists that are account-specific in this one place 
    ## invTransList is  list of strings -- so like an array
    tickersetlist.append(set()) #to track transactions without positions entries
    invTransList.append("<!--invTransList -->/n") #use append() to add a new member
    ofx1.append("<!--ofx1_init-->")
    ofx1b.append("<!--ofx1b_init-->")
    ofx2.append("<!--ofx2_init-->")
    ofx3.append("<!--ofx3_init-->")
    if len(invTransList) >99: 
      write("Abnormal. There appear to be more than 99 accounts. Entering pdb.")
      pdb.set_trace() #abnormal
    #not expecting more than 25 accounts
    invPosList.append("<!--invPosList -->/n") #adding a test string
    secDictList.append({})  #each account has dictionary of SECLIST securities secDictList is list of
       #dictionaries. So we are increasing the number of dictionaries as we added an account.

  return result  
  
def mk_income(inc_type): #Produce OFX entry for a dividend etc
  #inc_type can be DIV INTEREST CGLONG CGSHORT or MISC
  #pdb.set_trace() #qq breakpoint
  ofx1_local="<!-- build div--><INCOME>\n<INVTRAN>\n"
  #print("qq debugging",text,type,gen_FITID(text))
  ofx1_local+=gen_FITID_str(text) #whole unsplit string passed 
  #pdb.set_trace() #qq breakpoint
  #don't expect error, but keeping for now:
  try:
      ofx1_local+="<DTTRADE>"+split_text[T_date]+"120000\n" \
      +"<MEMO>"+get_memo_auto()+"\n</INVTRAN>\n <SECID>\n<UNIQUEID>"
  except:
      print("text:",text)
      print("split_text:",text)
      print("this_DB_line:",this_DB_line)# irrelevent if no symbol
      print("ofx1_local:",ofx1_local)
      #print(":",)
      debug_print("now to invoke the debugger error 33")
      pdb.set_trace() #qq breakpoint
  #don't expect error, but keeping for now:
  try:
      ofx1_local+=SecDB[SecDB_index][DB_CUSIP]+ \
       "\n<UNIQUEIDTYPE>CUSIP\n </SECID>\n<INCOMETYPE>"+inc_type+"\n<TOTAL>"+ \
       split_text[T_amt]+ \
       "\n<SUBACCTSEC>CASH\n<SUBACCTFUND>CASH\n</INCOME>\n" #omitting currency
  except:
      print("text:",text)
      print("split_text:",text)
      print("this_DB_line:",this_DB_line)# irrelevent if no symbol
      print("ofx1_local:",ofx1_local)
      #print(":",)
      debug_print("now to invoke the debugger, Error 34")
      pdb.set_trace() #qq breakpoint
  
  debug_print("still in mk_income",2)
  #pdb.set_trace() #qq breakpoint expect match. #qq      
  ofx1_local+=ofx_comment("end mk_income")
  return(ofx1_local)
  
def mk_RETOFCAP(): #Produce OFX entry for a RETOFCAP
  ofx1_local="<!-- build RETOFCAP--><RETOFCAP>\n<INVTRAN>\n"
  ofx1_local+=gen_FITID_str(text) #whole unsplit string passed 
  #pdb.set_trace() #qq breakpoint
  ofx1_local+="<DTTRADE>"+split_text[T_date]+"120000\n" \
  +"<MEMO>"+get_memo_auto()+"\n</INVTRAN>\n <SECID>\n<UNIQUEID>"

  ofx1_local+=SecDB[SecDB_index][DB_CUSIP]+ \
   "\n<UNIQUEIDTYPE>CUSIP\n </SECID>\n\n<TOTAL>"+ \
   split_text[T_amt]+ \
   "\n<SUBACCTSEC>CASH\n<SUBACCTFUND>CASH\n</RETOFCAP>\n" #omitting currency
 
  debug_print("Just left mk_RETOFCAP",2)
  #pdb.set_trace() #qq breakpoint expect match. #qq      
  ofx1_local+=ofx_comment("end RETOFCAP")
  return(ofx1_local)
  
def mk_inv_exp(): #Produce OFX entry for expense as ADR fee
  #pdb.set_trace() #qq breakpoint
  #expense in CSV as negative, but goes as positive into Total
  total_expense=str(float(split_text[T_amt])*-1)  
  ofx1_local="<!-- build inv exp-->\n<INVEXPENSE>\n<INVTRAN>\n"
  ofx1_local+=gen_FITID_str(text) #whole unsplit string passed 
  ofx1_local+="<DTTRADE>"+split_text[T_date]+"120000\n" \
  +"<MEMO>"+get_memo_auto()+"\n</INVTRAN>\n <SECID>\n<UNIQUEID>"
  ofx1_local+=SecDB[SecDB_index][DB_CUSIP]+ \
   "\n<UNIQUEIDTYPE>CUSIP\n </SECID>\n<TOTAL>"+total_expense+ \
   "\n<SUBACCTSEC>CASH\n<SUBACCTFUND>CASH\n</INVEXPENSE>\n" #omitting currency
  #pdb.set_trace() #qq breakpoint expect match. #qq      
  ofx1_local+=ofx_comment("end mk_inv_exp")
  return(ofx1_local)
def mk_bank_fake(trn_type): #Produce bank transaction with no symbol
  #Inserts $0 transaction to alert user to act based on MEMO
  ofx1b_local="<INVBANKTRAN>\n<STMTTRN>\n<TRNTYPE>"+trn_type+"\n"    
  ofx1b_local+="<DTPOSTED>"+split_text[T_date]+"120000\n<TRNAMT>"+"0.00"+"\n"
  ofx1b_local+=gen_FITID_str(text) #whole unsplit string passed # 
  ofx1b_local+="<NAME>Handle SPLIT in Money\n<MEMO>"+this_action+"\n"
  ofx1b_local+="</STMTTRN>\n<SUBACCTFUND>CASH\n</INVBANKTRAN>\n"
  ofx1b_local+=ofx_comment("end mk_bank_fake")
  return(ofx1b_local)
  
def mk_bank(trn_type): #Produce bank no symbol
  #BUT used for CIL despite symbol in history.
  #trn_type DEP 
  ofx1b_local="<INVBANKTRAN>\n<STMTTRN>\n<TRNTYPE>"+trn_type+"\n"    
  ofx1b_local+="<DTPOSTED>"+split_text[T_date]+"120000\n<TRNAMT>"+split_text[T_amt]+"\n"
  ofx1b_local+=gen_FITID_str(text) #whole unsplit string passed # 
  ofx1b_local+="<NAME>"+get_name_nos()+"\n<MEMO>"+get_memo_auto()+"\n"
  ofx1b_local+="</STMTTRN>\n<SUBACCTFUND>CASH\n</INVBANKTRAN>\n"
  ofx1b_local+=ofx_comment("end mk_bank")
  #pdb.set_trace() #qq breakpoint
  return(ofx1b_local)

def mk_Bank_sp(trn_type,extras): #special bank nosymbol
  #inc_type can be CHECK, CASH, DEP
  #extras has maybe <CHECKNUM> <NAME> <MEMO> with tags

  ofx1b_local="<INVBANKTRAN>\n<STMTTRN>\n<TRNTYPE>"+trn_type+"\n"    
  ofx1b_local+="<DTPOSTED>"+split_text[T_date]+"120000\n"
  ofx1b_local+="<TRNAMT>"+split_text[T_amt]+"\n"+gen_FITID_str(text) #whole unsplit string passed # 
 
  ofx1b_local+=extras #have caller add the newline char.
  ofx1b_local+="</STMTTRN>\n<SUBACCTFUND>CASH</INVBANKTRAN>\n"
  ofx1b_local+=ofx_comment("end mk_Bank_sp")
  return(ofx1b_local)
  
  
def do_trans(verb): #do transaction

  #For thingns like BUYSTOCK, SELLMF, and similar permutations.
  #These have a symbol.
  
  dt_ofx1="<!-- in do_trans -->\n" #local to i)
  
  dt_ofx1+="<"+verb+this_DB_line[DB_TYPE]+">\n<INV"+verb+">\n<INVTRAN>\n<FITID>"
  #Fidelity history has quantity negative for SELL. OFX wants positive.

  dt_ofx1+=gen_FITID(text) #whole unsplit string passed # += 
  dt_ofx1+=split_text[T_date][:6]+"\n<DTTRADE>"+split_text[T_date]+"120000\n"
  dt_ofx1+="<MEMO>"+get_memo_sym()+"\n</INVTRAN>\n <SECID>\n<UNIQUEID>"
  dt_ofx1+=this_DB_line[DB_CUSIP]+"\n<UNIQUEIDTYPE>CUSIP\n </SECID>\n"
  if  split_text[T_price] not in "": #if non-empty string
    if "DEBT" ==this_DB_line[DB_TYPE]:
      floated_history_price=float(split_text[T_price])
      if floated_history_price<2.0: #not yet in percent
        floated_history_price=floated_history_price*100 #make percent
      debt_unitprice= str(floated_history_price) #for debt UNITPRICE is in percent
      dt_ofx1+="<UNITS>"+split_text[T_qty]+"\n<UNITPRICE>"+debt_unitprice+"\n"
    else:
      dt_ofx1+="<UNITS>"+split_text[T_qty]+"\n<UNITPRICE>"+split_text[T_price]+"\n"
    
  else:
    dt_ofx1+="<UNITS>"+split_text[T_qty]+"\n<UNITPRICE>0"
  #the zero in commission and fees is expedient. Prevents blank
  dt_ofx1+="<COMMISSION>0"+split_text[T_commis]+"\n<FEES>0"+split_text[T_fees]+"\n<TOTAL>"+split_text[T_amt]
  dt_ofx1+="\n<SUBACCTSEC>CASH\n<SUBACCTFUND>CASH\n</INV"+verb+">\n"
  if "OPT" in this_DB_line[DB_TYPE]: #stuff like STOCK, MF, OPT
    dt_ofx1+="\n<OPT"+verb+"TYPE>"
    #pdb.set_trace() # qq in dt function. 
    if " OPENING TRANSACTION " in this_action:
       dt_ofx1+=verb+"TOOPEN\n<SHPERCTRCT>"+this_DB_line[DB_OPT_SHPERCTRCT]+"\n"
    else:  
       dt_ofx1+=verb+"TOCLOSE\n<SHPERCTRCT>"+this_DB_line[DB_OPT_SHPERCTRCT]+"\n"
    #pdb.set_trace() # qq in dt function. 
  elif "DEBT" == this_DB_line[DB_TYPE]: 
    if "BUY" in verb: #only for BUYDEBT
      dt_ofx1+="<ACCRDINT>0"+split_text[T_accrued_int]+"\n"
    else: #is SELL reason #one of CALL , SELL (the debt was sold), MATURITY
      if "REDEMPTION PAYOUT" in split_text[T_action]: reason= "MATURITY" #qqq
      elif "CALL" in split_text[T_action]: reason= "CALL" #qqq
      else: 
          reason= "SELL" #don't have examples of each, so logging.
          if DEBUG>0: log_qq1("warning: entered SELLDEBT as SELL, but could be else.")
      dt_ofx1+="<SELLREASON>"+reason+"\n"
      
  elif "OTHER"  in this_DB_line[DB_TYPE]:
      pass  # do nothing -- for some reason, OTHER does not get an element in this posititonS.
  elif "MF" in this_DB_line[DB_TYPE] or "STOCK" in this_DB_line[DB_TYPE]: #???   
    dt_ofx1+="\n<"+verb+"TYPE>"+verb+"\n"
  else: #unexpected
    dt_ofx1+="<!-- did not expect type "+this_DB_line[DB_TYPE]+"-->\n"
    debug_print("did not expect type "+this_DB_line[DB_TYPE]+"\n"+str(this_DB_line))
    if DEBUG>0: log_qq1("did not expect type "+this_DB_line[DB_TYPE])
    

  dt_ofx1+= "</"+verb+this_DB_line[DB_TYPE]+">\n" #adds closing tag, such as </SELLOPT> etc
  if "<UNITPRICE><" in dt_ofx1:
    print("error code 36")
    pdb.set_trace() # qq in dt function.
  return(dt_ofx1)
  
def deduce_type(split_text_list):

  if re.search("( PUT | CALL )\(",split_text_list[T_action]): #literal '(' at end
    debug_print("Option candidate found "+str(ln_ctr))
    debug_print("split_line= "+str(split_text_list))
    prob_type="OPT"
    
  elif re.match("[A-Z]{4}X",split_text_list[T_ticker]): 
    debug_print("MF candidate found "+str(ln_ctr))
    debug_print("split_line= "+str(split_text_list))
    prob_type="MF"
  
  elif re.search("( CPN |INTEREST )",split_text_list[T_action]): 
    debug_print("DEBT candidate found "+str(ln_ctr))
    debug_print("split_line= "+str(split_text_list))
    prob_type="DEBT"
  
  elif re.search("( AD[RS] EACH REP | PFD | LTD | PLC )",split_text_list[T_action]): #priority!
    debug_print("STOCK priority candidate found "+str(ln_ctr))
    debug_print("split_line= "+str(split_text_list))
    prob_type="STOCK"

    
  elif re.search("( REIT | LP | L P | ETF | TRUST \()",split_text_list[T_action]): 
    debug_print("OTHER candidate found "+str(ln_ctr))
    debug_print("split_line= "+str(split_text_list))
    prob_type="OTHER"
    
  elif re.search("( COM | &CO | CORPORATION | CORP | INC? \(|)",split_text_list[T_action]): #lower priority probably stock
    debug_print("STOCK secondary candidate found "+str(ln_ctr))
    debug_print("split_line= "+str(split_text_list))
    prob_type="STOCK"


  else:
    debug_print("No candidate found "+str(ln_ctr))
    debug_print("split_line= "+str(split_text_list))
    prob_type="no_opinion"
  
  return(prob_type)  
  
  

  
#def extract


#begin running here start beginbegin
#constants/literals:

DB_TICKER=0;DB_CUSIP=1;DB_TYPE=2;DB_SECNAME=3 #literals for SecDB element index (columns A B C D)
DB_DEBT_PAR=4;DB_DEBT_TYPE=5;DB_DEBT_DTMAT=6; #these are only used if Type is DEBT (columns E F G)
DB_OPT_reserved=4;DB_OPT_Type=5;DB_OPT_Strike=6;DB_OPT_DTEXPIRE=7;DB_OPT_SHPERCTRCT=8;
#these are only used if Type is OPT (columns E F G H I)

         #variables for processing split_text[] from Accounts_History*.csv
# T_* in about lines plus infered about line for non-fixed ones.

"""   OLD  ;T_qty=8;T_usd=9;T_price=10;T_commis=12 
T_fees=13;T_accrued_int=14;T_amt=15;T_settle=16 #more SecDB[] line literals after split.
"""


#global variables:
SecDB_index=0 #defining at the outer level to give global scope
h5_set=set() #global used in FITID generation -- declaring as empty set initially
h5_dup_ctr=0 #an integer
prev_date_str="" #used in FITID generation
dict_accts=dict() # declare empty dictionary.
# same as dict_accts={}
dict_index_list=[] #initially empty. Will populate as I populate dictionary. qq
files_written=[] #a list of files written to
ofx1=[] #a list for strings to build investment transactions
ofx1b=[] #a list for strings to build <INVBANKTRAN> transactions
ofx2=[] #a list for strings to build positions_files.
ofx3=[] #a list for strings to build <SECLIST> entries
split_text=[] #will become a list of strings
text=""
ptext="dummy"
phase="OFX0"
ln_ctr=0 #making this global to aid debugging qq

SecDB=[]
prev_date_str="" #used in FID generation.

this_account_index=0
tickerset= set() #to make sure we have SECLIST entry for everything
tickersetlist=[] #list for generating missing SECLIST for each account
#end global declarations.

#
#keep track of the different accounts for sorting etc
## empty debug csv and put header.
print("Fidelity csv 2 Ofx converter")
homepath=os.getenv('HOMEPATH') #from windows
if DEBUG>0:debug_print("the home path is "+str(homepath))
#determine the filename of the latest history.csv
#folder_path = r'%HOMEPATH%\Downloads'
#Requires F2O_DB.csv exist. If new, copy F2O_DB.csv to F2O_DB.csv
with open("F2O_DB.csv") as f:
    reader = csv.reader(f)
    SecDB = list(reader) #read what we have 
#print (SecDB[8][2])
if DEBUG>0:debug_print("len (SecDB) :"+str(len (SecDB)))

#begin first the account history part ended prelimaries
# more global list declaration
invTransList=[] #will be list of strings
invPosList=[] #will be list of strings
secDictList=[] #will be list of dictionaries for each account's SECLIST
this_DB_line=[] #will be data base line

file_type = r'\Downloads\Accounts_History*csv'
#files = glob.glob(homepath + file_type)
if "OVERRIDE_HISTORY_FILES" in  globals():
  files = glob.glob(OVERRIDE_HISTORY_FILES)
else:
  files = glob.glob(homepath + file_type) #default
if len(files)<1:  
  missing_csvs_fatal_error()

if DEBUG>2:debug_print(files) 
max_hist_file = max(files, key=os.path.getctime)
hist_file = open(max_hist_file,'r') #open for read #not pythonic

###################################

if DEBUG>1:
  debug_print("Breakpoint activates if DEBUG>1")
  pdb.set_trace() #keeping this one.

#hist_file = open(max_hist_file,'r') #open for read qq  but not needed in first work.
phase="OFX1" #phases are OFX1 -- reading and processing history.
         #OFX2 is processing history file
         #OFX3 is building the INFO section.

text = hist_file.readline()
#print (text, "text and type of:", type(text), "length: ", len(text))
#begin history reading loop

ln_ctr=1 # mainly for easy debug, but could have use. Corresponds to line number in history CSV
#gets pre-incremented in loop.c

while text != "":     #text has history line.
  #acct_index=0 #to allow for unexpected qq
  ln_ctr+=1 #qq for debugger use. starting with 1 to match csv spreadsheet.

  text = hist_file.readline()
  #text is new raw line
  if DEBUG>3:print (len(text)," is len(text) in line ", ln_ctr)   #sloppy.
  textqq=text # debug line only.
  #following line derived from https://stackoverflow.com/questions/38336518/remove-all-commas-between-quotes
  text=re.sub(r'(?!(([^"]*"){2})*[^"]*$),', '_', text) #replace any commas in quotes with underscore
  split_text=re.split('[ "]*,[ "]*',text) # now split_text[] is list of the line column contents and has removed leading and trailing spaces and quotes
  #debug_print("processing line "+str(ln_ctr)+"\n"+str(split_text))
  if "Run Date" in split_text[0]: # then this is the History header line.
    if DEBUG>3: debug_print(str(split_text))
    for i in range(len(split_text)):
      #Not all Accounts_History*.CSV have the same columns, so find dynamically from headings
      if "Quantity" in split_text[i]: T_qty=i
      elif "Price" in split_text[i]: T_price=i
      elif "Commission" in split_text[i]: T_commis=i
      elif "Fees" in split_text[i]: T_fees=i
      elif "Accrued Interest" in split_text[i]: T_accrued_int=i
      elif "Amount" in split_text[i]: T_amt=i
      elif "Settlement Date" in split_text[i]: T_settle=i
      elif "Action" in split_text[i]: T_action=i
      elif "Description" in split_text[i]: T_desc=i
      
    continue
  elif len(split_text) >8: #we are past the header line
      split_text[T_ticker]=split_text[T_ticker].lstrip(' -') #remove leading spaces and/or minus sign
      if "Financing" in split_text[T_heldIn]:
        #debug_print("Intentionally ignoring Financing line "+str(ln_ctr)) #qq ignore stuff
        #pdb.set_trace() #qq
        continue #do not process this line
        
      symbol=split_text[T_ticker] #for later use
      regexp=re.compile(r'/\d\d/\d\d\d\d') #probably contains a date in the mm/dd/yyyy format.
      if not regexp.search(split_text[T_date]): #making sure this starts with a date
        debug_print("continue history") #qq works
        continue #continue to next line in history
      
      #pdb.set_trace()
      #this_account_string=split_text[T_acct][-9:] #last 9 characters is account number (older way) OLD 2024
      #this_account_string=split_text[1].strip().split()[-1] # Split by space and get the last element (allow other lengths) OLD 2024
      this_account_string=split_text[T_acct_N].strip("\'") # new CSV layout 2025. Literalizing single quote not needed, but could help readabilty
      this_account_index=  acct_str2index(this_account_string) # function should return integer 0 to 5.... if 6 accounts
      
      ##ofx1[this_account_index]+="" #ofx1[this_account_index] stores results of one line
      #process a line from the history
      # debug p this_account_index
      date_parts= split_text[T_date].split("/") # getting array of just the date parts
      #check date_parts
      #pdb.set_trace() # qq check date parts

      if (len(date_parts)==3): # we have a record with a date to process.
        split_text[T_date]=date_parts[2]+date_parts[0][-2:]+date_parts[1] # re-write to yyyymmdd format.
            #Note [-2:] says only give last 2 characters of month field, needed due to csv file quirk.
            
      else:
        debug_print("looks like it is not a date")
        continue
      if (split_text[T_date] >= IGNORE_BEFORE_YYYYMMDD): # we have a record with a date new enough to process.
        #begin the transaction processing for history
        #symbol=split_text[T_ticker] # symbol previously computed. Reminder: processing one line in text. split_text is list of pieces of the line.
        this_DB_line=SecDB[SecDB_index] #copy for  use later VVVV
        if len(symbol)>0: #INCOME transactions do not have a symbol
          tickerset.add(split_text[T_ticker]) #checking for stuff in history not in positions.
          tickersetlist[this_account_index].add(split_text[T_ticker]) #checking for stuff each account.
        #print ("yyyymmdd ",split_text[T_date]," printed" +date_parts[2]+date_parts[0][-2:]+date_parts[1]) #qq
        account=split_text[T_acct_N].strip("\'") # 2025 CSV format
        if len(split_text) <4: #unexpected
          if DEBUG>0:debug_print("len(split_text) "+str(len(split_text)))
          debug_print("ln_ctr:"+ln_ctr)         
          pdb.set_trace() #check ln_ctr debugger variable
          
        if DEBUG>1: debug_print("ln_ctr:"+str(ln_ctr))
        #pdb.set_trace() #qq 

        this_desc=re.sub("&(?!amp;)", "&amp;",split_text[T_desc])
        this_action=re.sub("&(?!amp;)", "+",split_text[T_action]) #expedient
        #changed  & to &amp; big field of history CSV line
        #if "&" in this_action: pdb.set_trace() #qq 
        this_FITID_str= gen_FITID_str(text)  #whole unsplit string passed
        #debug_print("getting ready to generate stuff ")
        #pdb.set_trace() #check ln_ctr debugger variable
        
        if re.match("\W?(LOAN RETURNED|YOU LOANED|JOURNALED |...CREASE COLLATERAL|YOU LOANED)",this_action): 
          #expect to ignore these ; \W? is to make more tolerant
          debug_print("ignoring this_action "+str(this_action),2)
          continue
          #we are ignoring this history CSV line.
        
        elif symbol in "": 
          #then it is an INTEREST or  (INCOME or BANK transaction with no symbol)
          #there is no symbol except if the core account is a 
          if "Electronic Funds Transfer Received"in split_text[T_desc]:
            mk_Bank("PAYMENT") #qqqxxx
                        
            
          elif re.search("(Check\s+Paid) #\s*(?P<cknum>\d+)\s*[(]", this_action):
            
            ms=re.search("(Check\s+Paid) #\s*(?P<cknum>\d+)\s*[(]", this_action)
            msg= "<CHECKNUM>"+ms.group('cknum')+"\n<NAME>Check Paid #"+ms.group('cknum')+"\n<MEMO>Check Paid #"+ms.group('cknum')+"\n"          
            ofx1b[this_account_index]+=mk_Bank_sp("CHECK",msg)
            
          elif re.match("(DIRECT DEPOSIT)",this_action): 
            ofx1b[this_account_index]+=mk_bank("CASH")
          elif re.match("(INTEREST EARNED|DIRECT DEBIT)",this_action): 
            ofx1b[this_account_index]+=mk_bank("DEP")
     
     
          else:
            ofx1b[this_account_index]+=mk_bank("OTHER") #" Actually Money ignores <TRNTYPE> tag value.
            #else covers MARGIN INTEREST, 
        

        else:
            #there is a symbol and is not INTEREST
            #inside history.. phase==OFX1
            SecDB_index=  findTickerInSecDB( symbol)
            this_DB_line=SecDB[SecDB_index] #copy for  use later VVVV
            if re.match("(YOU BOUGHT|REINVESTMENT) ",this_action):
              ofx1[this_account_index]+="<!-- You Bought -->"
              ofx1[this_account_index]+=do_trans("BUY")
              #pdb.set_trace() #qq breakpoint
              
            #elif  "YOU SOLD" in this_action:
            elif re.match("(YOU SOLD|REDEMPTION FROM|REDEMPTION PAYOUT|REVERSE SPLIT) ",this_action):
              ofx1[this_account_index]+="<!-- You Sold -->"
              ofx1[this_account_index]+=do_trans("SELL")
              #pdb.set_trace() #qq breakpoint
            elif re.search("((EXPIRED|TRANSACTION) (PUT|CALL)) ",this_action):
              try:
                if float(split_text[T_qty])>0:
                  ofx1[this_account_index]+=do_trans("BUY")
                elif float(split_text[T_qty])<0:
                  ofx1[this_account_index]+=do_trans("SELL")
                else:
                  debug_print("Unexpected split_text[T_qty] val: "+str(split_text[T_qty]))
              except:
                if DEBUG>1:
                  debug_print("Unexpected ERROR split_text[T_qty] val: "+str(split_text[T_qty]))
                  pdb.set_trace() #qq breakpoint

              #pdb.set_trace() #qq breakpoint
      #on expire, Look at T_qty in csv
       # if call and call=-1, sell to close, if +1, buy to close
       # if T_qty  neg, sell to close, If positive , buy to close
       
              

            elif re.match("(DIVIDEND RECEIVED|ROYALTY TR PYMT) ",this_action):
              ofx1[this_account_index]+=mk_income("DIV")
            elif re.match("MERGER ",this_action):
              #special case... need to do SPLIT in Money. This is just to alert user
              #will make $0 dividend which can be voided
              ofx1b[this_account_index]+=mk_bank_fake("OTHER") #" Actually Money ignores <TRNTYPE> tag value.
              
                            
              
            elif re.match("(RETURN OF CAPITAL) ",this_action):
              ofx1[this_account_index]+=mk_RETOFCAP()
            elif "LONG-TERM CAP GAIN" in this_action:
              ofx1[this_account_index]+=mk_income("CGLONG")
            elif "SHORT-TERM CAP GAIN" in this_action:
              ofx1[this_account_index]+=mk_income("CGSHORT")
            elif re.match("(INTEREST) ",this_action):
              ofx1[this_account_index]+=mk_income("INTEREST")
            elif re.match("(IN LIEU OF FRX) ",this_action):
              ofx1b[this_account_index]+=mk_bank("DEP") #in sym section, but mk_bank() does not use
                        
              
            #elif re.match("(LOAN|FOR)" ,this_action): #old bogus match
            elif re.match("LOAN " ,this_action): #watch for partial match
              ofx1[this_account_index]+="<!-- loan -->" #generate only comment
              if DEBUG > 3: print(" (LOAN ) ", this_action)
              ##pdb.set_trace() #qq breakpoint 

             
            elif re.search("FOREIGN TAX",this_action): 
              NameAndMemo= "<NAME>Foreign Tax\n<MEMO>"+get_memo_auto()+" "+symbol+"\n"
              ofx1b[this_account_index]+=mk_Bank_sp("OTHER",NameAndMemo)
              ##ofx1[this_account_index]+="<!-- FOREIGN TAX PAID -->"
              #snag data for investment expense?  Symbol is present
                
            elif re.search("FEE .* AD[RS] ",this_action): 
              ofx1[this_account_index]+=mk_inv_exp()
            
            #elif re.search("FEE .* AD[RS] ",this_action): 
              #NameAndMemo= "<NAME>ADR FEE\n<MEMO>"+this_action+"\n"    
              #ofx1b[this_account_index]+=mk_Bank_sp("OTHER",NameAndMemo)
              
              
            elif re.search("FEE ",this_action):
              NameAndMemo= "<!-- other fee -->\n<NAME>Other FEE\n<MEMO>"+this_action+"\n"    
              ofx1b[this_account_index]+=mk_Bank_sp("OTHER",NameAndMemo)


              

            else:
              #pdb.set_trace() #qq breakpoint
              ofx1[this_account_index]+=ofx_comment("not covered")
              if DEBUG>0: log_qq1("last else")
              debug_print("Not yet Implemented line: "+str(ln_ctr)+"\n"+str(split_text)) #qq
              #pdb.set_trace() #qq breakpoint expect match.
              if DEBUG > 3: print("not covered so far",this_action)
              ##pdb.set_trace() #qq breakpoint
          #end generation if symbol
   
        #we have a piece to save in the right spot.
        #if ln_ctr > 8:#pdb.set_trace() #qq breakpoint
        #print("acct line 333: ",account) #qqqq
        acct_index= acct_str2index(account) #using shared function
        #invTransList[acct_index]+=ofx1[this_account_index] # list, indexed by account, of transaction content
          #append the ofx1[this_account_index] content to the proper spot in proper <INVTRANLIST>
           #acct_index identifies which account gets the string we just did
        ##pdb.set_trace()
        #print("test 338 qq")
        #print ("type (acct_index) , len(invTransList) :",type (acct_index), len(invTransList))
        #print("")
        while (acct_index+1) > len(invTransList): #probably while not needed... just if
          ##pdb.set_trace() #qq
          s="<!--"+str(acct_index)+" -->" #use append, not extend
          invTransList.append(s) #make it big enough '
          debug_print("thing I thought was not needed was needed")
          pdb.set_trace() #qq
        if len(invTransList) >25: pdb.set_trace() #qq
        invTransList[acct_index]+=ofx1[this_account_index] # list, indexed by account, of transaction content
        #if len(invTransList) >5: pdb.set_trace() #qq

      else: #NOT len(date_parts)==3)  #qq
        if DEBUG>3:debug_print ("ignoring older transaction in line "+str(ln_ctr)+" dated "+str(date_parts)) #qq
        continue
         
      
  #end main reading loop
  # have one line of ofx1[this_account_index] accumulated. Add to   
    
#processed all history transaction lines 1111111111111111

debug_print("processed transactions;  ln_ctr= "+str(ln_ctr)) #qq
#pdb.set_trace() #qq breakpoint expect match. #qq
#lets see qq
debug_print("len(invTransList) "+str(len(invTransList)) ,2) 
#if len(invTransList) >5: pdb.set_trace() #qq  
##pdb.set_trace() #qq breakpoint

    
    
    #print (len(date_parts[2])," part 2 then 0 ",len(date_parts[0])) #qq
    #print (split_text)
    
    
    #text="vvv" #qq

  #begin positions OFX2 ended main transactions  reading loop
if AutoGen==1:
  print("Exiting the special AutoGen mode, having only written F2O_DB.csv and no OFX files.",
    "\n Now remove the \"AutoGen=1\" from the F2O_cfg.py file to switch back to normal mode!")
    
  exit() #back to the OS.

#=============22222222222222222222222222=========
phase="OFX2" #on to the positions file
debug_print("phase=OFX2, so on to the positions file")
#positions file processing
#positions_file
#no date in file, so may use filename date...
#Constants for indexes into the split_ptext list.
#note: the first DTASOF determines date of recorded quotes.
#could  close hist_file and open pos_file now
# seek(0) can reset file pointer.
# https://stackoverflow.com/questions/3505479/undo-a-file-readline-operation-so-file-pointer-is-back-in-original-state


homepath=os.getenv('HOMEPATH') #from windows ## duplicated
file_type = r'\Downloads\Portfolio_Positions*.csv' #was Portfolio_Positions_*.csv, which works too
#filesp = glob.glob(homepath + file_type)
if "OVERRIDE_POSITIONS_FILES" in globals():
  filesp=glob.glob(OVERRIDE_POSITIONS_FILES)
else:
  filesp = glob.glob(homepath + file_type) #default
if len(filesp)<1:  
  missing_csvs_fatal_error()

max_pos_file = max(filesp, key=os.path.getctime)
#first get date info from the file, 
with open(max_pos_file, 'rb') as file: #short term open
    file.seek(-60, os.SEEK_END)  # Note minus sign 60 catches "\n\n"blah"
    lastLine = file.read() #lastLine should be a string
     #examples of last line
    #Date downloaded 03/24/2023 9:33 AM ET 
#done with reading last line to get date.

if DEBUG>0:debug_print("len(lastLine), lastLine"+str(len(lastLine))+str( lastLine))


#date_pat= ('(downloaded )(.+) ET"') #also OK
date_pat= '(downloaded )(.+) ET"' #

#date_pat= '(downloaded )([^"']+)' #not a single or double quote does not work
m=re.search(date_pat,lastLine, flags=re.DOTALL) #make more tolerant to the last characters
if m != None:
  res=m.group(2) #normal\
else:
  print("Positions file is ",max_pos_file)
  print("Did not recognize date n last line of Positions file: ",lastLine)
  if DEBUG > 0:
    pdb.set_trace() #qq breakpoint
  else:
    sys.exit("Exiting; run with DEBUG>0 to invoke debugger.")

#res= lastLine[13:] #gets rid of the leading "Date downloaded"
dateobj=parse(res, dayfirst=False) #giving date object.
#we now have parsed a date and time from the bottom line of the positions file. 
#The first DTASOF in the OFX determines date of recorded quotes in Money.

#Constants:
MKT_prev_closed=0;MKT_open=1;MKT_closed_today=2  
#action plan:
if (dateobj.weekday() >4)|(dateobj.hour*60+dateobj.minute) < (8*60+30): # weekend, or before 8:30AM
                                      # (saturday is 5)
  mkt_state=MKT_prev_closed 
  pos_date =  dateobj - datetime.timedelta(days=1)  #the day before #M
  #pdb.set_trace() #qq breakpoint
  days_n=1
  while (pos_date.weekday()>4):
    pos_date =  dateobj - datetime.timedelta(days=days_n) #back up to friday yet?   
    days_n+=1 #set up to test the day earlier
elif  (dateobj.hour*60+dateobj.minute) < (16*60+0): # before 4:00PM or 16:00:
  mkt_state=MKT_open
  pos_date =  dateobj - datetime.timedelta(days=1)  #the day before #M
  #pdb.set_trace() #qq breakpoint
  days_n=1
  while (pos_date.weekday()>4):
    pos_date =  dateobj - datetime.timedelta(days=days_n) #back up to friday yet?   
    days_n+=1 #set up to test the day earlier

else:
  mkt_state=MKT_closed_today #market was open today, but now has closed
  pos_date =  dateobj
  
#DT_Ymd = datetime.datetime.strftime(strftime(   #the first DTASOF determines date of recorded quotes.
dt_Ymd =pos_date.strftime("%Y%m%d")
dt_download=dt_Ymd+"120000"
dtasof_ele=("<DTASOF>"+dt_Ymd+"120000\n") #coulf move \n
dtpriceasof_ele=("<DTPRICEASOF>"+dt_Ymd+"120000\n")

if DEBUG>2:debug_print("dt_Ymd ="+dt_Ymd+"  "+ dtasof_ele )
    #example <DTASOF>20230317120000
     #        <DTASOF>20230324120000
  


#now that the file was closed, reopen in line mode.

pos_file = open(max_pos_file,'r') #open for read #not pythonic
#pdb.set_trace() #qq breakpoint


#shares SecDB list of ...  and SecDB_index=  find TickerInSecDB
        #constants:
        #offsets into SecDB lines after split
DB_TICKER=0;DB_CUSIP=1;DB_TYPE=2;DB_SECNAME=3 #literals for SecDB element index
DB_PARVALUE=4


#P_AccountNumber=0;P_AccountName=1;P_Symbol=2;P_Description=3;P_Quantity=4;P_LastPrice=5
#P_LastPriceChg=6;P_CurrentValue=7;P_TdyGain =8;P_TdyGain_pc=9;P_TotalGain=10
#P_TotalGain_pc=11;P_PercentOfAccount=12;P_CostBasisTotal=13;P_AverageCostBasis=14;P_subacct=15
#Comments above duplicate globals defined about line 40 to aid coding

if DEBUG >4:print (ptext, "ptext and type of:", type(ptext), "length: ", len(ptext))
#begin positions reading loop
pln_ctr=0 # initialize positions file line counter; used for debugging purposes
for ptext_line in pos_file: #continues until all lines read
  ptext_line=re.sub(r'(?!(([^"]*"){2})*[^"]*$),', ' ', ptext_line) #replace any commas in quotes with space 2026-1-24
  ptext=ptext_line
  if len(ptext)<20: #Long enough for date line, but not nearly blank lines
    continue #ignore blank or nearly blank lines.
  #process all lines in the file
  #pacct_index=0 #to allow for unexpected qq
  if DEBUG >6:print (ptext, "ptext and type of:", type(ptext), "length: ", len(ptext))
  pln_ctr+=1 #qq for debugger use Is for file, not each account
  if DEBUG>4:
    print (pln_ctr,"_P508 ",)  #qq,
    #if pln_ctr>0: pdb.set_trace() #qq

  if len(ptext) <4: 
    debug_print("len(ptext) <4; error 41")
    pdb.set_trace()
  #ptext is new raw line
  if DEBUG >4:debug_print(str(len(ptext))+" is len(ptext)")   #qq
  #print ("qq")
  ptext=ptext.replace("$", "")   #delete all '$'  --OFX contains no $ signs.
  split_ptext=ptext.split(",") # now split_ptext[] is list of the line column contents
  
  if "Account Number" in split_ptext[0]: # then this is the History header line.
    if DEBUG>3: debug_print(str(split_ptext))
    for i in range(len(split_ptext)):
      #Not all Portfolio_Positions*.CSV files have the same columns, so find dynamically from headings  
      if "Account Number" in split_ptext[i]: P_AccountNumber=i
      elif "Quantity" in split_ptext[i]: P_Quantity=i
      elif "Symbol" in split_ptext[i]: P_Symbol=i
      elif "Description" in split_ptext[i]: P_Description=i 
      elif "Last Price Change" in split_ptext[i]: P_LastPriceChg=i
      elif "Last Price" in split_ptext[i]: P_LastPrice=i #After
      elif "Current Value" in split_ptext[i]: P_CurrentValue=i

  
  #MOST  Fidelity account numbers are 9 chars but some are 5
  if not re.match("^\w{5,9}$",split_ptext[P_AccountNumber]): #    Fidelity account numbers are 5 to 9 alphanumeric characters
    #debug_print("ignoring this ptext line "+str(split_ptext)) #qq
    continue #not a date, so do not process line.

  if (len(split_ptext) >=16) and (len(split_ptext[P_LastPrice])>3):  #yes, if the format changes, that breaks this code.
      #exceptions this catches includes Pending Activity and dead stuff like ACRE  
   
    #process a line from the positions
    #no date number in these, but computed dtasof_ele previously
    #begin the processing for positions

    try:
      symbol= split_ptext[P_Symbol] #AKA  ticker
      symbol=re.search('\w+', symbol).group() #be rid of leading spaces or minus or trailing "**"
                                             #returns what matched the RegEx
    except:
      print("ptext: ",ptext)
      print("pln_ctr: ",pln_ctr)
      print("split_ptext: ",split_ptext)
      print("symbol: ",symbol)    
      print("now to invoke the debugger error 42")
      pdb.set_trace() #breakpoint
 
    

    this_account_string=split_ptext[P_AccountNumber] #into the positions csv
    this_account_index=  acct_str2index(this_account_string) # function should return integer 0 to 5.... if 6 accounts
    
    #still processing positions.
    SecDB_index=  findTickerInSecDB( symbol) #shared function

 
    if SecDB_index<0 and DEBUG>3:
      debug_print("ticker in positions not yet found in F2O_DB.csv: "+ symbol)
      #this will become common. For now, can run FidDBgather.py, but that will not be an option at some point.

    tickerset.discard(symbol) #idea is to list things in transactions to tick off against postitions.
    tickersetlist[this_account_index].discard(symbol) #for each account
    #Sec_type #must be one of STOCK, MF, OTHER, DEBT
    Sec_type=SecDB[SecDB_index][DB_TYPE] #Sec_type is type of position, but also more.
     
    #this_DB_line=SecDB[SecDB_index] #produces a list with current line
    cusip=SecDB[SecDB_index][DB_CUSIP] #a string from the database
    p_secname=SecDB[SecDB_index][DB_SECNAME]


    phase="OFX3" #begin OFX3 but still in positions processing ptext references ok
    debug_print("phase=OFX3, so more positions processing")
    if ((Sec_type=="STOCK")|(Sec_type=="MF")|(Sec_type=="OTHER")|(Sec_type=="OPT")|(Sec_type=="DEBT")):
      #333333333333333333

      ofx3[this_account_index]+= "<"+Sec_type+"INFO>\n<SECINFO>\n<SECID>\n<UNIQUEID>"+cusip+"\n<UNIQUEIDTYPE>CUSIP\n</SECID>\n"
      #e.g.:<UNIQUEID>316071109 <UNIQUEIDTYPE>CUSIP</SECID>
      ofx3[this_account_index]+="<SECNAME>"+p_secname+"\n<TICKER>"+symbol+"\n"      #<SECNAME>FIDELITY CONTRAFUND<TICKER>FCNTX
      if DEBUG>3: ofx3[this_account_index]+="<!--in "+phase+" OFX3 2 -->"
        
      if Sec_type in "DEBT": # 
          ofx3[this_account_index]+="<UNITPRICE>100\n" #using 100% for DEBT
          ofx3[this_account_index]+=dtasof_ele +" <!-- "+phase+" beta12 -->"  
      elif Sec_type in "MF": # 
          ofx3[this_account_index]+="<UNITPRICE>1\n" #using 1 for MF
          ofx3[this_account_index]+=dtasof_ele +" <!-- "+phase+" beta12 -->"  

      ofx3[this_account_index]+="<CURRENCY>\n<CURRATE>1.000\n<CURSYM>USD  </CURRENCY>\n</SECINFO>\n"
      #up to</SECINFO>; Some variation can follow
      if (Sec_type=="OPT"):
        debug_print("processed transactions;  ln_ctr= "+str(ln_ctr)+" error 43") #qq
        #pdb.set_trace() #qq breakpoint expect match. #qq
        #ofx3[this_account_index]+="<!-- Add extra INFO for "+Sec_type+" -->\n"  #qq
        ofx3[this_account_index]+="<OPTTYPE>"+SecDB[SecDB_index][DB_OPT_Type]
        ofx3[this_account_index]+="\n<STRIKEPRICE>"+SecDB[SecDB_index][DB_OPT_Strike]
        ofx3[this_account_index]+="\n<DTEXPIRE>"+SecDB[SecDB_index][DB_OPT_DTEXPIRE]
        ofx3[this_account_index]+="\n<SHPERCTRCT>"+SecDB[SecDB_index][DB_OPT_SHPERCTRCT]+"\n" #usually 100
        
      elif (Sec_type=="DEBT"):
        ofx3[this_account_index]+="<PARVALUE>1000.00<DEBTTYPE>"+SecDB[SecDB_index][DB_DEBT_TYPE]+"\n<!-- Add extra INFO for "+Sec_type+" -->\n"
        #always <DEBTTYPE>COUPON??? Also, money needs <PARVALUE> item, but ignores value.
        
      ofx3[this_account_index]+="</"+Sec_type+"INFO>\n"
   
    #begin OFX2new ended building ofx3 above; stuff below would be probably ofx2
    phase="OFX2new"  #picking up with OFX2
    debug_print("phase=OFX2new, so adding more to the OFX2 section build")

    
    ofx2[this_account_index]+= "<POS"+Sec_type+">\n<INVPOS>\n<SECID>\n<UNIQUEID>"+cusip+"\n<UNIQUEIDTYPE>CUSIP\n</SECID>\n"
    ofx2[this_account_index]+= "<HELDINACCT>CASH\n<POSTYPE>" #now will deduce LONG or SHORT
    if (float(split_ptext[P_Quantity]) <0): #negative quantity should indicate short.
      ofx2[this_account_index]+= "SHORT\n"
    else:
      ofx2[this_account_index]+= "LONG\n"
    ofx2[this_account_index]+= "<UNITS>"+split_ptext[P_Quantity]+"\n"
          
      #now getting fancy a bit. NEED mkt_state which is one of MKT_prev_closed=0;MKT_open=1;MKT_closed_today=2  
    if mkt_state==MKT_open: #mkt_state previously set by calculation.
    
      #yesterday's closing price is (current price) - (gain today)
      unitprice_ele="<UNITPRICE>"+str(round(float(split_ptext[P_LastPrice])-float(split_ptext[P_LastPrice]),2))+"\n" #special if market open
      
      #yesterday's value is (current value) - (value gain today)        
      try:
        tdy_gain_float= float(split_ptext[P_TdyGain])
      except:
        tdy_gain_float=0.0 #sometimes not a number for today's gain expecially MMF.
      mktval_ele="<MKTVAL>"+str(round(float(split_ptext[P_Quantity])-tdy_gain_float,2))+"\n" #special if market open
      
    else:
      unitprice_ele="<UNITPRICE>"+split_ptext[P_LastPrice]+"\n"
      mktval_ele="<MKTVAL>"+split_ptext[P_CurrentValue]+"\n"
    #having figured those, lets continue building ofx3[this_account_index] after UNITS
    ofx2[this_account_index]+= unitprice_ele+mktval_ele+dtpriceasof_ele
    #omitting <CURRENCY><CURRATE>1.0<CURSYM>USD</CURRENCY> spec says optional
    ofx2[this_account_index]+= "</INVPOS></POS"+Sec_type+">\n"
    #end positions reading and saving  loop

#begin OFX3new ended  positions reading.
phase="OFX3new"
debug_print("phase=OF3new2 so adding on to the OFX3 section")
for local_acct, local_account_index in dict_accts.items(): # pulling key,value from dictionary
  SecDB_index=local_account_index
  
  this_account_index=  local_account_index
  ofx3[this_account_index]+= ofx_comment("Bonus position:")

  for local_symbol in tickersetlist[this_account_index]: #not empty yet so add ofx3 info.
    SecDB_index=  findTickerInSecDB( local_symbol)
    Sec_type=SecDB[SecDB_index][DB_TYPE] #Sec_type is type of position, but also more.
    p_secname=SecDB[SecDB_index][DB_SECNAME]
    cusip=SecDB[SecDB_index][DB_CUSIP]
       #section of code duplicated from phase3.  Could become function.
    if ((Sec_type=="STOCK")|(Sec_type=="MF")|(Sec_type=="OTHER")|(Sec_type=="OPT")|(Sec_type=="DEBT")):
      #3x3x3x3x3x3x3x3x3x Section below largely duplicated, but keeping it independent but still using global variables.
      

      ofx3[this_account_index]+= "<"+Sec_type+"INFO>\n<SECINFO>\n<SECID>\n<UNIQUEID>"+cusip+"\n<UNIQUEIDTYPE>CUSIP\n</SECID>\n"
      #e.g.:<UNIQUEID>316071109 <UNIQUEIDTYPE>CUSIP</SECID>
      ofx3[this_account_index]+="<SECNAME>"+p_secname+"\n<TICKER>"+local_symbol+"\n"      #<SECNAME>FIDELITY CONTRAFUND<TICKER>FCNTX
      if DEBUG>3: ofx3[this_account_index]+="<!--in "+phase+" OFX3 1 -->"


      if Sec_type in "DEBT": # 
          ofx3[this_account_index]+="<UNITPRICE>100\n" #using 100% for DEBT
          ofx3[this_account_index]+=dtasof_ele +" <!-- "+phase+" beta12 -->"  
      elif Sec_type in "MF": # 
          ofx3[this_account_index]+="<UNITPRICE>100\n" #using 1 for MF
          ofx3[this_account_index]+=dtasof_ele +" <!-- "+phase+" beta12 -->"  
          
      
      ofx3[this_account_index]+="<CURRENCY>\n<CURRATE>1.000\n<CURSYM>USD  </CURRENCY>\n</SECINFO>\n"
      #up to</SECINFO>; Some variation can follow
      if (Sec_type=="OPT"):
        #ofx3[this_account_index]+="<!-- Add extra INFO for "+Sec_type+" -->\n"  #qq
        ofx3[this_account_index]+="<OPTTYPE>"+SecDB[SecDB_index][DB_OPT_Type]
        ofx3[this_account_index]+="\n<STRIKEPRICE>"+SecDB[SecDB_index][DB_OPT_Strike]
        ofx3[this_account_index]+="\n<DTEXPIRE>"+SecDB[SecDB_index][DB_OPT_DTEXPIRE]
        ofx3[this_account_index]+="\n<SHPERCTRCT>"+SecDB[SecDB_index][DB_OPT_SHPERCTRCT]+"\n" #usually 100
        
      elif (Sec_type=="DEBT"):
        ofx3[this_account_index]+="<PARVALUE>1000.00<DEBTTYPE>"+SecDB[SecDB_index][DB_DEBT_TYPE]+"\n<!-- Add extra INFO for "+Sec_type+" -->\n"
        #always <DEBTTYPE>COUPON??? Also, money needs <PARVALUE> item, but ignores value.
        
      ofx3[this_account_index]+="</"+Sec_type+"INFO>\n"
      # end section of code duplicated from phase3. 
    debug_print("added residual entries to OFX SECLIST",2)
   
    #end 3x3x3x3x3x3x3
#3x3xadd_end
    
          
debug_print("residual tickerset to add to OFX SECLIST: "+str(tickerset) +"\n"+str(tickersetlist),2) #qq
if DEBUG >7:pdb.set_trace() #qq breakpoint 
debug_print ("Processed history info from "+str(max_hist_file))
debug_print ("Processed position info from "+ str(max_pos_file))
#====================3333333333333=========
#working on <SECLIST>
#for each seclist item for this account
#make 


#hard part is done. Now to produce the OFX files
#for acct in 

#ofx0 is header, 
ofx0="OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\nSECURITY:NONE\nENCODING:USASCII\nCHARSET:1252\n"
ofx0+="COMPRESSION:NONE\nOLDFILEUID:NONE\nNEWFILEUID:NONE\n\n"
ofx0+="<OFX>\n<SIGNONMSGSRSV1>\n<SONRS>\n<STATUS>\n<CODE>0\n<SEVERITY>INFO\n<MESSAGE>SUCCESS\n"
ofx0+="</STATUS>\n<DTSERVER>"+dt_download+"\n<LANGUAGE>ENG\n<FI>\n<ORG>fidelity.com\n<FID>7776\n" # <DTSERVER> is discarded
ofx0+="</FI>\n</SONRS>\n</SIGNONMSGSRSV1>\n<INVSTMTMSGSRSV1>\n<INVSTMTTRNRS>\n<TRNUID>0\n<STATUS>\n<CODE>0\n"
ofx0+="<SEVERITY>INFO\n<MESSAGE>SUCCESS\n</STATUS>\n<INVSTMTRS>\n"+dtasof_ele+""
ofx0+="<CURDEF>USD\n<INVACCTFROM>\n<BROKERID>fidelity.com\n<ACCTID>" #continues in loop with acct number
ofx0a="\n</INVACCTFROM>\n<INVTRANLIST>\n<DTSTART>20230226120000\n<DTEND>"+dt_download+"\n"  #DTEND from postitions file 
#then comes the transactions in ofx1[this_account_index].
ofx1z="\n</INVTRANLIST>\n<INVPOSLIST>\n"

#then comes the positions in ofx3[this_account_index] gathered...
debug_print("ready to make ofx2a") #
ofx2a="</INVPOSLIST>\n<!-- no <INVBAL> section-->\n</INVSTMTRS>\n</INVSTMTTRNRS>\n</INVSTMTMSGSRSV1>\n<SECLISTMSGSRSV1>\n<SECLIST>\n"
ofx3a="</SECLIST>\n</SECLISTMSGSRSV1>\n</OFX>"  #no <INVBAL> section
#Do have SECLIST from ofx3. p invPosList[n]

#


#https://stackoverflow.com/questions/69205854/iterating-over-dictionary-in-python-and-using-each-value

if "OVERRIDE_WRITE_FOLDER" in  globals():
  write_folder = OVERRIDE_WRITE_FOLDER
else:
  write_folder = WRITE_FOLDER #default
 
for this_acct, n in dict_accts.items(): # pulling key,value from dictionary
  debug_print("Writing file for acct "+str(this_acct)+" n="+str(n))
  
  with open (write_folder+"Fid"+this_acct+dt_Ymd+".ofx", "wb") as an_ofx:

    #debug_print("ready to write a file") #qq

    #ofx1b contains  <INVBANKTRAN> transactions
    if DEBUG>3:
      an_ofx.write(ofx0+this_acct+ofx0a+"<!--ofx0a to 1-->"+ofx1[n]+"<!--ofx1 to 1b-->"+ofx1b[n]+"<!--ofx1b to 1z-->"+ofx1z+"<!--ofx1z to 2-->"+ofx2[n]+"<!--ofx2 to 2a-->"+ofx2a+"<!--ofx2a to 3-->"+ofx3[n]+"<!--ofx3 to 3a-->"+ofx3a)
      
    else: #normal writing of the file.
      an_ofx.write(ofx0+this_acct+ofx0a+ofx1[n]+ofx1b[n]+ofx1z+ofx2[n]+ofx2a+ofx3[n]+ofx3a)
    files_written.append(write_folder+"Fid"+this_acct+dt_Ymd+".ofx") #accumulating to print to screen at the end.
    # wrote one file
    
#files written.   
print("Done running. There were "+str(len(dict_accts))+" OFX files written:")
for a_filename in files_written: print(a_filename)
if "LAST_DEBUG_MESSAGE" in  globals():
  #primary purpose in case special debugging is in use.
  print(LAST_DEBUG_MESSAGE+" debug warning from F2O_cfg.py")
if DEBUG>3: 
  debug_print("ready to exit program") #qq
  pdb.set_trace() #qq breakpoint 
  