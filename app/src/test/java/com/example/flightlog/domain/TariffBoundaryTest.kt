package com.example.flightlog.domain

import com.example.flightlog.data.db.TariffEntity
import org.junit.Assert.assertEquals
import org.junit.Test

class TariffBoundaryTest {
    @Test fun effectiveMonthIsInclusiveAndIndependentOfListOrder() {
        val dec = TariffEntity(2026, 12, 1000.0)
        val jan = TariffEntity(2027, 1, 1500.0)
        val mar = TariffEntity(2027, 3, 1700.0)
        val rates = listOf(dec, jan, mar)
        for (first in rates) for (second in rates.filter { it != first }) {
            val order = listOf(first, second, rates.single { it != first && it != second })
            for ((offset, expected) in listOf(dec, jan, jan, mar).withIndex()) {
                val year = if (offset == 0) 2026 else 2027
                val month = if (offset == 0) 12 else offset
                assertEquals(expected, CalculationEngine.getActiveTariff(order, year, month))
            }
        }
        val empty = CalculationEngine.calculateMonthlyReport(emptyList(), null, jan)
        assertEquals(0, empty.totalMinutes)
        assertEquals(0.0, empty.totalPayment, 0.00001)
    }
}
