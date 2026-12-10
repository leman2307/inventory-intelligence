
def calculate_average_consumption(history):
    if not history:
        return 0.0

    return sum(history) / len(history)


def predict_stock_depletion(current_stock, history):
    if current_stock == 0:
        return 0.0

    average = calculate_average_consumption(history)

    if average == 0:
        return None

    days_remaining = current_stock / average

    return round(days_remaining, 2)
if __name__ == "__main__":
    history = [8000, 10000, 9000, 12000,
               11000, 10000, 10000]

    current_stock = 28000

    average = calculate_average_consumption(history)
    days = predict_stock_depletion(current_stock, history)

    print("Product: Milk")
    print("Current stock:", current_stock, "ml")
    print("Average daily consumption:", average, "ml")
    print("Days remaining:", days)