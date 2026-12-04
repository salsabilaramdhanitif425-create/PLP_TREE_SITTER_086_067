CHECK FUNCTION Order.calculate_tax
    REQUIRE PARAMETER tax_rate TYPE float
END

CHECK FUNCTION OrderService.process_order
    REQUIRE ARGUMENT calculate_tax TYPE float
END

CHECK FUNCTION Order.__init__
    REQUIRE VARIABLE total TYPE float
END

CHECK FUNCTION calculate_bulk_price
    REQUIRE RETURN TYPE float
    REQUIRE OPERATOR *
    REQUIRE OPERATOR -
    REQUIRE OPERATOR +
END