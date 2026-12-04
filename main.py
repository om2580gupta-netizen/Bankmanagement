import json
import random
import string


class Bank:
    
    data = []  #dummy data

    with open("data.json", "r") as fs:
        data = json.loads(fs.read())

    @staticmethod
    def __update():
        with open("data.json", "w") as fs:
            fs.write(json.dumps(Bank.data))

    @classmethod
    def __genrate_account(cls):
        digit = random.choices(string.digits, k=3)
        alpha = random.choices(string.ascii_letters, k=2)
        special = random.choices("~!@#$%^&*", k=1)
        all = digit + alpha + special

        random.shuffle(all)
        return "".join(all)

    def createaccount(self):
        info = {
            "name": input("Enter your name: "),
            "age": int(input("Enter your age: ")),
            "phone": int(input("Enter your contact no: ")),
            "email": input("Enter your email id: "),
            "pin": int(input("Enter your pin: ")),
            "account no": Bank.__genrate_account(),
            "balance": 0
        }

        if info["age"] < 18 or len(str(info["pin"])) != 4:
            print("your not eigible for creating account")
        else:

            print("bank account has been succesfully creted")
            for key, value in info.items():
                print(f"{key}:{value}")

            Bank.data.append(info)
            Bank.__update()

    def DepositeMoney(self):
        accountno = input("Enter your account number: ")
        pin = int(input("Enter your pin: "))
        user = [
            i for i in Bank.data
            if i["account no"] == accountno and i["pin"] == pin
        ]

        if user == False:
            print("User not found...!! ")
        else:
            amount = int(input("Enter amount to be deposited: "))

            if(amount > 10000 or amount <= 0):
                print("Sorry the amount is too much to deposit ")
            else:
                user[0]["balance"] += amount
                Bank.__update()
                print("Amount deposited successfully...")

    def WithdrawMoney(self):
        accountno = input("Enter your account number: ")
        pin = int(input("Enter your pin: "))
        user = [
            i for i in Bank.data
            if i["account no"] == accountno and i["pin"] == pin
        ]

        if user == False:
            print("User not found...!! ")
        else:
            amount = int(input("Enter amount to withdraw: "))

            if(user[0]["balance"] < amount):
                print("Insufficient balance..")
            else:
                user[0]["balance"] -= amount
                Bank.__update()
                print("Amount deposited successfully...")

    def AccessDetail(self):
        accountno = input("Enter your account number: ")
        pin = int(input('Enter your pin: '))

        user = []
        for i in Bank.data:
            if i["account no"] == accountno and i["pin"] == pin:
                user.append(i)
        else:
            print("No such user exists....")
            

        for key,values in user[0].items():
            print(f"{key} : {values}")

    def UpdatingDetails(self):
        accountno = input("Enter your account number: ")
        pin = int(input('Enter your pin: '))

        user = []
        for i in Bank.data:
            if i["account no"] == accountno and i["pin"] == pin:
                user.append(i)

        if not user:
            print("No such user exists")

        else:

            print("You can not change your account number and balance: ")

            print("Fill the details for change or leave it empty....")

            new_info = {
                "name": input("Enter your new name: "),
                "age" : input("Enter your age: "),
                "email" : input("Enter your update email:  "),
                "phoneNo." : input("Enter your phone no.: "),
                "pin" : input("Enter your new pin: ")
            }

            if new_info["name"] != "":
                user[0]["name"] = new_info["name"]  

            if new_info["age"] != "":
                user[0]["age"] = int(new_info["age"])

            if new_info["email"] != "":
                user[0]["email"] = new_info["email"]

            if new_info["phoneNo."] != "":
                user[0]["phone"] = int(new_info["phoneNo."])

            if new_info["pin"] != "":
                if len(new_info["pin"]) == 4:
                    user[0]["pin"] = int(new_info["pin"])
            Bank.__update()
            print("Information updated successfully........")
            






    def DeleteUser(self):
        accountno = input("Enter your account number: ")
        pin = int(input('Enter your pin: '))

        user = []
        for i in Bank.data:
            if i["account no"] == accountno and i["pin"] == pin:
                user.append(i)
        else:
            print("No such user exists....")

        check = input("Do you really want to delete your account (Y/N): ")
        if check == "N" or check == "n":
            print("Bypassed")
        else:
            Bank.data.remove(user[0])
            Bank.__update()
            print("User deleted successfully...")





        

user = Bank()

print("press 1 for Creating account: ")
print("press 2 for Deposite a amount: ")
print("press 3 for Withdraw account: ")
print("press 4 for Accessing the details of customer: ")
print("press 5 for Updating the details of any customer: ")
print("press 6 for Deleting any user: ")


choice = int(input("Enter your choice: "))

if choice == 1:
    user.createaccount()
    print(user.data)

if choice == 2:
    user.DepositeMoney()

if choice == 3:
    user.WithdrawMoney()

if choice == 4:
    user.AccessDetail()

if choice == 5:
    user.UpdatingDetails()

if choice == 6:
    user.DeleteUser()






